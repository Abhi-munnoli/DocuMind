from io import BytesIO

from fastapi.testclient import TestClient

from documind.models import Chunk, Document
from documind.retrieval import RetrievedChunk


def test_upload_chat_history_and_delete_lifecycle(backend):
    app, _config, providers = backend
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/documents",
            files={"file": ("notes.txt", b"DocuMind stores local evidence and page citations.", "text/plain")},
        )
        assert uploaded.status_code == 202
        document = uploaded.json()
        assert document["id"]
        assert client.get(f"/api/documents/{document['id']}/status").json()["status"] == "ready"
        detail = client.get(f"/api/documents/{document['id']}").json()
        assert "local evidence" in detail["extracted_text"]
        assert detail["content"] == detail["extracted_text"]
        assert "summary" in detail

        response = client.post("/api/chat/query", json={"question": "What does DocuMind store?"})
        assert response.status_code == 200
        body = response.json()
        assert body["abstained"] is False
        assert "[notes.txt, p. 1]" in body["answer"]
        assert body["citations"][0]["document_name"] == "notes.txt"
        assert "local evidence" in providers.generator.prompts[0]

        history = client.get(f"/api/chat/conversations/{body['conversation_id']}")
        assert [message["role"] for message in history.json()] == ["user", "assistant"]
        assert client.get("/api/system/models").status_code == 200
        metric_response = client.get("/api/system/metrics")
        assert metric_response.status_code == 200
        assert metric_response.json()["active_jobs"] == 0
        assert "uploads_total" in metric_response.json()
        assert 0 <= metric_response.json()["disk_percent"] <= 100
        assert client.delete(f"/api/documents/{document['id']}").json()["deleted"] is True
        assert client.get("/api/documents").json() == []


def test_unsupported_upload_is_rejected_without_storing(backend):
    app, _config, _providers = backend
    with TestClient(app) as client:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("payload.exe", b"bad", "application/octet-stream")},
        )
        assert response.status_code == 400
        assert client.get("/api/documents").json() == []


def test_document_upload_alias_uses_same_handler(backend):
    app, _config, _providers = backend
    with TestClient(app) as client:
        response = client.post(
            "/api/documents/upload",
            files={"file": ("contract.txt", b"Supported upload route.", "text/plain")},
        )
        assert response.status_code == 202
        assert response.json()["filename"] == "contract.txt"


def test_reprocessing_replaces_existing_chunks(backend):
    app, _config, _providers = backend
    with TestClient(app) as client:
        uploaded = client.post(
            "/api/documents",
            files={"file": ("repeat.txt", b"Reprocessing must replace indexed chunks safely.", "text/plain")},
        )
        document_id = uploaded.json()["id"]

        response = client.post(f"/api/documents/{document_id}/reprocess")

        assert response.status_code == 202
        assert client.get(f"/api/documents/{document_id}/status").json()["status"] == "ready"
        detail = client.get(f"/api/documents/{document_id}").json()
        assert detail["extracted_text"] == "Reprocessing must replace indexed chunks safely."


def test_multiple_documents_upload_and_process_together(backend):
    app, _config, _providers = backend
    with TestClient(app) as client:
        response = client.post(
            "/api/documents/upload",
            files=[
                ("files", ("first.txt", b"First source text.", "text/plain")),
                ("files", ("second.txt", b"Second source text.", "text/plain")),
            ],
        )
        assert response.status_code == 202
        assert {item["filename"] for item in response.json()["documents"]} == {"first.txt", "second.txt"}
        documents = client.get("/api/documents").json()
        assert {item["status"] for item in documents} == {"ready"}


def test_pdf_question_citation_preserves_original_page_number(backend):
    import pymupdf as fitz

    app, _config, _providers = backend
    app.state.service.providers.generator.result = "The unique project code is amber-otter-731 [S1]."
    pdf = fitz.open()
    pdf.new_page().insert_text((72, 72), "This page discusses unrelated office hours.")
    pdf.new_page().insert_text((72, 72), "The unique project code is amber-otter-731.")
    content = pdf.tobytes()
    pdf.close()

    with TestClient(app) as client:
        uploaded = client.post(
            "/api/documents/upload",
            files={"file": ("pages.pdf", content, "application/pdf")},
        )
        assert uploaded.status_code == 202
        document_id = uploaded.json()["id"]
        assert client.get(f"/api/documents/{document_id}/status").json()["status"] == "ready"
        document = client.get(f"/api/documents/{document_id}").json()
        assert document["page_count"] == 2
        detail = client.get(f"/api/documents/{document['id']}").json()
        assert detail["pages"][1] == {
            "page": 2,
            "text": "The unique project code is amber-otter-731.",
        }
        answer = client.post(
            "/api/chat/query",
            json={"question": "What is the unique project code?"},
        ).json()
        assert answer["citations"][0]["page"] == 2
        assert "[pages.pdf, p. 2]" in answer["answer"]


def test_chat_abstains_when_no_matching_evidence(backend):
    app, _config, providers = backend
    providers.generator.result = "[S1] Unsupported answer."
    with TestClient(app) as client:
        response = client.post("/api/chat/query", json={"question": "What is in this empty library?"})
        assert response.status_code == 200
        assert response.json()["abstained"] is True
        assert response.json()["answer"] == "I could not find sufficient supporting information in your uploaded documents to answer this question."
        assert response.json()["citations"] == []


def test_chat_rejects_unrecognized_citation_ids(backend):
    app, _config, providers = backend
    with TestClient(app) as client:
        client.post(
            "/api/documents",
            files={"file": ("evidence.txt", b"The capital of Paris is supported by evidence.", "text/plain")},
        )
        providers.generator.result = "[S999] Fabricated citation."
        response = client.post("/api/chat/query", json={"question": "What is the capital of Paris?"})
        assert providers.generator.prompts
        assert response.json()["abstained"] is True
        assert response.json()["citations"] == []


def test_chat_abstains_if_any_answer_sentence_lacks_a_citation(backend):
    app, _config, providers = backend
    with TestClient(app) as client:
        client.post(
            "/api/documents",
            files={"file": ("evidence.txt", b"The capital of Paris is supported by evidence.", "text/plain")},
        )
        providers.generator.result = "The source contains evidence. [S1]"
        response = client.post("/api/chat/query", json={"question": "What is the capital of Paris?"})
        assert response.json()["retrieval"]["result_count"] > 0
        assert response.json()["abstained"] is True
        assert response.json()["answer"] == "I could not find sufficient supporting information in your uploaded documents to answer this question."


def test_chat_accepts_citations_after_sentence_punctuation(backend):
    app, _config, _providers = backend
    service = app.state.service
    document = Document(
        id="doc-citation", filename="policy.txt", stored_name="policy.txt",
        media_type="text/plain", size_bytes=60, status="ready",
    )
    chunk = Chunk(
        id="chunk-citation", document_id=document.id, ordinal=0, page=2,
        text="The daily meal cap applies only to approved business travel.",
    )
    evidence = [RetrievedChunk(chunk, document, 1.0, 1.0, None)]

    response = service._validate_generated(
        "The daily meal cap applies only to approved business travel. [S1]",
        evidence,
        "conversation",
    )

    assert response["abstained"] is False
    assert response["answer"] == "The daily meal cap applies only to approved business travel [policy.txt, p. 2]."
    assert response["citations"][0]["page"] == 2


def test_chat_normalizes_spaced_source_citations(backend):
    app, _config, _providers = backend
    service = app.state.service
    document = Document(
        id="doc-spaced-citation", filename="policy.txt", stored_name="policy.txt",
        media_type="text/plain", size_bytes=60, status="ready",
    )
    chunk = Chunk(
        id="chunk-spaced-citation", document_id=document.id, ordinal=0, page=2,
        text="AWS Lambda executes backend logic for the ticketing service.",
    )
    evidence = [RetrievedChunk(chunk, document, 1.0, 1.0, None)]

    response = service._validate_generated(
        "AWS Lambda executes backend logic [ S 1 ].",
        evidence,
        "conversation",
    )

    assert response["abstained"] is False
    assert response["answer"] == "AWS Lambda executes backend logic [policy.txt, p. 2]."
    assert response["citations"][0]["page"] == 2


def test_chat_rejects_a_citation_without_an_answer(backend):
    app, _config, _providers = backend
    service = app.state.service
    document = Document(
        id="doc-citation-only", filename="policy.txt", stored_name="policy.txt",
        media_type="text/plain", size_bytes=60, status="ready",
    )
    chunk = Chunk(
        id="chunk-citation-only", document_id=document.id, ordinal=0, page=2,
        text="AWS Lambda executes backend logic for the ticketing service.",
    )
    evidence = [RetrievedChunk(chunk, document, 1.0, 1.0, None)]

    response = service._validate_generated("[ S1 ]", evidence, "conversation")

    assert response["abstained"] is True
    assert response["citations"] == []


def test_chat_retries_uncited_draft_with_strict_citation_instruction(backend):
    app, _config, providers = backend

    class SequenceGenerator:
        def __init__(self):
            self.prompts = []
            self.responses = [
                "The backend logic runs in AWS Lambda.",
                "AWS Lambda runs the backend logic [S1].",
            ]

        def generate(self, prompt):
            self.prompts.append(prompt)
            return self.responses.pop(0)

    providers.generator = SequenceGenerator()
    with TestClient(app) as client:
        client.post(
            "/api/documents",
            files={"file": ("architecture.txt", b"AWS Lambda runs the backend logic.", "text/plain")},
        )
        response = client.post("/api/chat/query", json={"question": "Which service runs backend logic?"})

    assert response.json()["abstained"] is False
    assert "AWS Lambda" in response.json()["answer"]
    assert len(providers.generator.prompts) == 2
    assert "previous draft did not satisfy the citation requirements" in providers.generator.prompts[1]


def test_chat_abstains_when_valid_citation_does_not_overlap_its_claim(backend):
    app, _config, providers = backend
    with TestClient(app) as client:
        client.post(
            "/api/documents",
            files={"file": ("evidence.txt", b"The capital of Paris is supported by evidence.", "text/plain")},
        )
        providers.generator.result = "The population is 99 million [S1]."
        response = client.post("/api/chat/query", json={"question": "What is the capital of Paris?"})
        assert response.json()["retrieval"]["result_count"] > 0
        assert response.json()["abstained"] is True
        assert response.json()["citations"] == []


def test_follow_up_questions_keep_conversation_context_for_retrieval(backend, monkeypatch):
    app, _config, providers = backend
    with TestClient(app) as client:
        client.post(
            "/api/documents",
            files={"file": ("travel.txt", b"Meal reimbursements are capped at 45 dollars per day.", "text/plain")},
        )
        service = app.state.service
        original_search = service.retriever.search
        queries = []

        def recording_search(db, query, top_k=5, document_ids=None):
            queries.append(query)
            return original_search(db, query, top_k, document_ids)

        monkeypatch.setattr(service.retriever, "search", recording_search)
        providers.generator.result = "[S1] The daily limit is 45 dollars. [S1]"
        first = client.post("/api/chat/query", json={"question": "What is the meal reimbursement limit?"}).json()
        second = client.post(
            "/api/chat/query",
            json={"question": "What about the daily amount?", "conversation_id": first["conversation_id"]},
        ).json()

        assert second["conversation_id"] == first["conversation_id"]
        assert "meal reimbursement limit" in queries[1]


def test_health_reports_degraded_optional_services(backend):
    app, _config, _providers = backend
    with TestClient(app) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "degraded"


def test_summary_comparison_and_index_endpoints(backend):
    app, _config, providers = backend
    with TestClient(app) as client:
        first = client.post(
            "/api/documents",
            files={"file": ("first.txt", b"First document discusses local indexing.", "text/plain")},
        ).json()
        second = client.post(
            "/api/documents",
            files={"file": ("second.txt", b"Second document discusses evidence citations.", "text/plain")},
        ).json()

        providers.generator.result = "No source markers in this response."
        summary = client.post("/api/documents/summarize", json={"document_id": first["id"]}).json()
        assert summary["generated_by"] == "extractive_fallback"
        assert "local indexing" in summary["summary"]

        comparison = client.post(
            "/api/documents/compare", json={"document_ids": [first["id"], second["id"]]},
        ).json()
        assert comparison["abstained"] is True
        assert comparison["citations"] == []
        assert client.post("/api/index/rebuild").status_code == 200
