# Integrated AI Customer Service Chatbot

An integrated, multilingual AI-powered customer service platform that automates knowledge retrieval, customer evidence analysis, support ticket management, sentiment detection, escalation, and customer communication.

The application combines six task modules into one customer-facing chatbot using **Python, Streamlit, FastAPI, Ollama, Llama 3, RAG, and IndicTrans2**.

---

## 1. Project Overview

Customer support systems often require separate processes for answering questions, checking documents, creating tickets, identifying urgent issues, and supporting customers who communicate in different languages.

This project brings these capabilities together into one integrated application.

The chatbot can:

- Answer customer questions using an approved knowledge base.
- Retrieve relevant information and provide source references.
- Analyze customer-submitted evidence and identify matches, conflicts, and missing information.
- Create and update support tickets.
- Assign ticket priority, routing, and SLA information.
- Analyze sentiment, emotion, and conversation history.
- Identify high-risk situations and escalate issues when required.
- Support English, Hindi, Kannada, Telugu, and Sanskrit.
- Maintain conversation context and handle language switching.
- Generate customer-facing responses using a locally running LLM.

## 2. Project Architecture

The project consists of six task modules.

| Task | Module | Main responsibility |
|---|---|---|
| Task 1 | Knowledge Base Pipeline | Ingest, validate, and maintain approved knowledge documents |
| Task 2 | Customer Evidence Analyzer | Extract and compare information from customer evidence |
| Task 3 | Support Ticket Automation | Create, update, prioritize, and route support tickets |
| Task 4 | RAG Knowledge Assistant | Retrieve relevant knowledge and generate grounded answers |
| Task 5 | Sentiment & Escalation Engine | Analyze sentiment, risk, and escalation requirements |
| Task 6 | Multilingual Chatbot | Detect languages, translate queries and responses, and maintain language context |

### High-level workflow

1. A customer enters a message through the Streamlit interface.
2. The multilingual module detects the customer's language.
3. The message is normalized and translated into English when required.
4. The orchestration layer identifies the request and selects the relevant task.
5. The relevant task processes the request:
   - Knowledge questions use Task 4.
   - Evidence-related requests use Task 2.
   - Ticket-related requests use Task 3.
   - Task 1 maintains the knowledge source used by Task 4.
6. Task 5 evaluates sentiment, conversation context, and escalation risk.
7. The local LLM helps formulate the final customer-facing response.
8. Task 6 translates the response into the customer's language when required.
9. Streamlit displays the response and maintains conversation state.

Tasks 5 and 6 operate within the integrated chatbot workflow rather than requiring separate FastAPI services.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Streamlit | Customer-facing chatbot interface |
| FastAPI | Backend APIs for Tasks 1–4 |
| Uvicorn | FastAPI application server |
| Ollama | Local LLM runtime |
| Llama 3 | Local language model |
| RAG | Retrieval-augmented question answering |
| IndicTrans2 | Multilingual translation |
| Presidio | PII detection and privacy-related processing |
| GLiNER | Context-based entity verification |
| Pytest | Automated testing |
| Tesseract OCR | Text extraction from image-based evidence |

The integrated application uses a locally running Ollama model named `llama3:latest`.

## 4. Project Directory Structure

The main project directory contains the following task folders:

```text
GEN---AI-course/
│
├── task1_kb_pipeline/
│   ├── app/
│   ├── tests/
│   ├── venv/
│   └── requirements.txt
│
├── task2_customer_evidence_analyzer/
│   ├── app/
│   ├── tests/
│   ├── venv/
│   └── requirements.txt
│
├── task3_support_ticket_automation/
│   ├── app/
│   ├── tests/
│   ├── venv/
│   └── requirements.txt
│
├── task4_rag_knowledge_assistant/
│   ├── app/
│   ├── tests/
│   ├── final_knowledge_base/
│   │   └── documents/
│   ├── venv/
│   └── requirements.txt
│
├── task5_sentiment_escalation/
│
├── task6_multilingual_chatbot/
│   └── src/
│
└── customer_service_chatbot_LLM/
    ├── src/
    │   └── main.py
    ├── venv/
    └── requirements.txt
```

*Note: This is a high-level representation of the project folders. Individual modules contain additional source files, configuration files, and test directories.*

## 5. Prerequisites

The project is designed to run locally on Windows.

Required software:

- Windows 10 or Windows 11
- Python
- pip
- Git (if cloning the project)
- Ollama
- Llama 3 model
- Tesseract OCR for OCR-based evidence processing

The development environment used Python 3.12 for several task environments. The integrated chatbot environment was also tested with Python 3.14.

Check the installed versions:

```powershell
python --version
pip --version
ollama --version
```

### Install Ollama

Download and install Ollama:

https://ollama.com/download

Download the model:

```powershell
ollama pull llama3:latest
```

Verify the installed model:

```powershell
ollama list
```

Start the Ollama service if it is not already running:

```powershell
ollama serve
```

Ollama uses port `11434` by default.

If the port is already occupied, check whether Ollama is already running before attempting to start another instance.

## 6. Environment Setup

Each task and the integrated chatbot has its own virtual environment.

Open PowerShell in the project root.

### Install dependencies for an individual task

For example, Task 4:

```powershell
Set-Location ".\task4_rag_knowledge_assistant"

.\venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

Repeat the process for the other task folders and the integrated chatbot folder.

For the integrated chatbot:

```powershell
Set-Location ".\customer_service_chatbot_LLM"

.\venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
```

If PowerShell prevents virtual-environment activation, the project can still be executed using the virtual environment's Python executable directly:

```powershell
.\venv\Scripts\python.exe --version
```

This is the execution method used in the project commands below.

## 7. Starting the Application

The system uses separate terminals for the backend services, Ollama, and the Streamlit interface.

Start the required services in separate PowerShell terminals.

### Terminal 1 — Ollama

```powershell
ollama serve
```

Ollama API:

```text
http://127.0.0.1:11434
```

### Terminal 2 — Task 4: RAG Knowledge Assistant

```powershell
Set-Location ".\task4_rag_knowledge_assistant"

.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Service:

```text
http://127.0.0.1:8000
```

### Terminal 3 — Task 2: Customer Evidence Analyzer

```powershell
Set-Location ".\task2_customer_evidence_analyzer"

.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

Service:

```text
http://127.0.0.1:8001
```

### Terminal 4 — Task 3: Support Ticket Automation

```powershell
Set-Location ".\task3_support_ticket_automation"

.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Service:

```text
http://127.0.0.1:8002
```

### Terminal 5 — Task 1: Knowledge Base Pipeline

```powershell
Set-Location ".\task1_kb_pipeline"

$env:KB_API_KEY = "test-api-key"

.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

Service:

```text
http://127.0.0.1:8003
```

The API key above is a development/testing value. Configure a secure value for deployment.

### Terminal 6 — Integrated Streamlit Chatbot

```powershell
Set-Location ".\customer_service_chatbot_LLM"

.\venv\Scripts\python.exe -m streamlit run .\src\main.py --server.port 8501
```

Open the chatbot in a browser:

```text
http://localhost:8501
```

Keep the required backend services and Ollama running while using the integrated application.

## 8. Service and Port Reference

| Component | Port | Endpoint |
|---|---:|---|
| RAG Knowledge Assistant | 8000 | `/chat/ask` |
| Customer Evidence Analyzer | 8001 | `/evidence/analyze` |
| Support Ticket Automation | 8002 | `/tickets` |
| Knowledge Base Pipeline | 8003 | Depends on the API operation |
| Streamlit Chatbot | 8501 | Web interface |
| Ollama | 11434 | `/api/chat`, `/api/generate` |

FastAPI interactive documentation can generally be accessed through:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8001/docs
http://127.0.0.1:8002/docs
http://127.0.0.1:8003/docs
```

The exact available operations are defined by each service's API implementation.

## 9. Individual Task Methodologies

### Task 1 — Knowledge Base Pipeline

**Objective:** Maintain a controlled and validated knowledge base for customer support.

Main workflow:

1. Accept knowledge documents through the ingestion interface/API.
2. Validate document type and file size.
3. Check document content for suspicious or unsafe instructions.
4. Process and prepare document content.
5. Evaluate document quality.
6. Detect unchanged documents and avoid unnecessary reprocessing.
7. Maintain approved knowledge documents for retrieval.

Supported knowledge content used in the project includes Markdown and TXT documents.

The knowledge base includes LearnSphere support information such as:

- Course enrollment
- Learner progress and certificates
- Live classes and attendance
- Payments and refunds
- Study group guidelines
- Technical support

### Task 2 — Customer Evidence Analyzer

**Objective:** Analyze customer-submitted evidence and compare it with the customer's claims.

Main workflow:

1. Receive customer evidence.
2. Extract text from documents and images.
3. Apply OCR when necessary.
4. Identify important information such as:
   - Reference numbers
   - Dates
   - Amounts
   - Course names
   - Payment information
5. Compare extracted evidence with the customer's statement.
6. Identify matches, conflicts, and unverified information.
7. Request clarification when evidence is missing or unclear.

Possible outcomes include:

- Match
- Conflict
- Unverified
- Clarification required

The analyzer also includes validation, job tracking, and temporary-data retention/cleanup handling.

### Task 3 — Support Ticket Automation

**Objective:** Automate support ticket creation and management.

Main workflow:

1. Identify a support issue.
2. Collect required customer information.
3. Check whether an existing ticket can be reused.
4. Create a new ticket or update an existing ticket.
5. Assign priority and status.
6. Determine the appropriate support team.
7. Calculate and track SLA information.
8. Return ticket details to the chatbot.

Ticket information includes:

- Ticket ID
- Priority
- Status
- Assigned team
- Customer contact information
- SLA deadline
- SLA status
- Support handling information

The system also handles missing contact information and repeated issues to reduce duplicate ticket creation.

### Task 4 — RAG Knowledge Assistant

**Objective:** Generate accurate answers using approved support documentation.

Main workflow:

1. Receive a customer question.
2. Retrieve relevant knowledge documents.
3. Identify supporting evidence.
4. Construct a grounded LLM prompt.
5. Generate an answer using the configured language model.
6. Include source references.
7. Return an insufficient-evidence response when the available documentation does not support an answer.

The assistant is designed to avoid inventing policy details and to distinguish documented information from missing information.

Example knowledge documents:

```text
final_knowledge_base/
└── documents/
    ├── course_enrollment.md
    ├── learner_progress_and_certificates.md
    ├── live_classes_and_attendance.md
    ├── payments_and_refunds.md
    ├── study_group_guidelines.md
    └── technical_support.md
```

Main API endpoint:

```text
POST /chat/ask
```

### Task 5 — Sentiment and Escalation Engine

**Objective:** Identify customer dissatisfaction and urgent support situations.

The engine analyzes:

- Current customer message
- Conversation history
- Sentiment
- Emotion
- Sarcasm and tone
- Confidence
- Issue context
- Risk indicators

Escalation conditions include:

- High-risk customer situations.
- Three consecutive negative messages.
- Negative issues remaining unresolved for at least 15 minutes.

The engine supports:

- Immediate escalation for high-risk cases.
- Normal support routing.
- After-hours on-call handling for urgent situations.
- Escalation audit information.
- Duplicate escalation prevention.

Task 5 is integrated into the chatbot rather than running as an independent API service.

### Task 6 — Multilingual Chatbot

**Objective:** Allow customers to interact with the chatbot in multiple languages.

Supported languages:

| Language | Code |
|---|---|
| English | EN |
| Hindi | HI |
| Kannada | KN |
| Telugu | TE |
| Sanskrit | SA |

Main workflow:

1. Detect the customer's language.
2. Normalize the incoming text.
3. Translate the question into English when required.
4. Pass the English question to the relevant processing module.
5. Generate the response using the English-language workflow.
6. Translate the response back into the customer's language.
7. Display the localized answer.
8. Maintain session and conversation context.

The module also supports language switching and preservation of important names, identifiers, dates, and reference codes.

IndicTrans2 is used for translation.

## 10. Testing Instructions

The project uses Pytest for automated testing.

Run tests from the relevant task directory.

### Task 1

```powershell
Set-Location ".\task1_kb_pipeline"

.\venv\Scripts\python.exe -m pytest -v
```

### Task 2

```powershell
Set-Location ".\task2_customer_evidence_analyzer"

.\venv\Scripts\python.exe -m pytest -v
```

### Task 3

```powershell
Set-Location ".\task3_support_ticket_automation"

.\venv\Scripts\python.exe -m pytest -v
```

### Task 4

```powershell
Set-Location ".\task4_rag_knowledge_assistant"

.\venv\Scripts\python.exe -m pytest -v
```

### Task 5

```powershell
Set-Location ".\customer_service_chatbot_LLM"

.\venv\Scripts\python.exe -m pytest -v
```

### Task 6

```powershell
Set-Location ".\customer_service_chatbot_LLM"

.\venv\Scripts\python.exe -m pytest -v
```

*Tasks 5 and 6 are integrated modules. Their test suites should be run from the locations containing their actual test files. The commands above assume those tests are included in the integrated chatbot test discovery path; adjust the test path if they are stored separately.*

### Python compilation check

From the integrated chatbot directory:

```powershell
.\venv\Scripts\python.exe -m py_compile .\src\main.py
```

Compile the source directory:

```powershell
.\venv\Scripts\python.exe -m compileall .\src
```

### Historical consolidated test results

The recorded consolidated test snapshot was:

| Task | Test files | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Task 1 | 31 | 49 | 0 | 1 |
| Task 2 | 9 | 38 | 0 | 0 |
| Task 3 | 2 | 24 | 0 | 0 |
| Task 4 | 3 | 19 | 0 | 0 |
| Task 5 | 4 | 23 | 0 | 0 |
| Task 6 | 6 | 73 | 0 | 0 |
| **Total** | **55** | **226** | **0** | **1** |

The Task 4 suite was subsequently updated and a focused regression run recorded 21 passing tests.

The single skipped test in the consolidated snapshot was a legacy Microsoft Word COM test.

These are recorded development results, not a claim that every live end-to-end scenario has been validated on every machine.

## 11. Example Usage

### Example 1 — Course enrollment

Customer:

```text
How can I enroll in a course?
```

Expected workflow:

1. Detect the request as a knowledge question.
2. Retrieve the course enrollment documentation.
3. Generate an answer supported by the retrieved content.
4. Return the answer with source references.

### Example 2 — Payment evidence

Customer:

```text
I paid for my course, but my dashboard is not activated.
```

The customer can submit an invoice or payment evidence.

Expected workflow:

1. Extract payment information.
2. Compare the evidence with the customer's statement.
3. Identify matching and missing information.
4. Return findings or request clarification.

### Example 3 — Support ticket

Customer:

```text
I am unable to access my course.
```

Expected workflow:

1. Identify the support issue.
2. Collect missing contact information if necessary.
3. Check for an existing ticket.
4. Create or update the ticket.
5. Return the ticket ID and status.

### Example 4 — Multilingual interaction

Kannada example:

```text
ನಾನು ಈ ಕೋರ್ಸ್‌ಗೆ ಹೇಗೆ ಸೇರಬಹುದು?
```

Telugu example:

```text
మీ సహాయానికి చాలా ధన్యవాదాలు!
```

Sanskrit example:

```text
पाठ्यक्रमस्य समाप्तेः अनन्तरं प्रमाणपत्रं प्राप्स्यामि किम्?
```

The intended workflow is to detect the language, process the request through the English-language backend workflow, and return a localized response.

### Example 5 — Escalation

Customer:

```text
My payment was deducted twice, and nobody has resolved my issue.
```

Expected workflow:

1. Analyze the message and conversation history.
2. Identify potential financial risk.
3. Trigger escalation when the configured risk conditions are met.
4. Record the escalation reason.
5. Route the issue according to support handling rules.

## 12. Troubleshooting

### Problem: Ollama connection error

Check whether Ollama is running:

```powershell
Invoke-RestMethod -Uri "http://localhost:11434/api/tags"
```

If it is not running:

```powershell
ollama serve
```

### Problem: Model not found

Check installed models:

```powershell
ollama list
```

Download the required model:

```powershell
ollama pull llama3:latest
```

### Problem: Port already in use

Check the process using a port:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

Replace `8000` with the port you want to inspect.

Do not start a second service on a port that is already occupied by the required application.

### Problem: Python package not found

Use the Python executable from the correct task environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Make sure the command is executed from the appropriate project directory.

### Problem: FastAPI service unavailable

Check that:

- The correct task directory is selected.
- The task's virtual environment exists.
- Required dependencies are installed.
- The service is running on its assigned port.
- The integrated application's service configuration points to the correct endpoint.

### Problem: Slow LLM responses

Local LLM inference depends on available CPU, RAM, and model size.

The project was tested with CPU-based inference. Response generation can therefore take considerably longer than cloud-hosted inference.

Avoid starting unnecessary background applications when running the model on a resource-constrained machine.

### Problem: Translation memory allocation error

IndicTrans2 inference may require substantial memory.

The development process encountered a memory-allocation issue during a multilingual runtime test. A successful unit-test result alone should not be interpreted as proof that every live translation workflow will work under all hardware conditions.

## 13. Security and Reliability Considerations

The project includes several measures to improve reliability:

- Controlled knowledge ingestion.
- Input validation and document checks.
- Prompt-injection-aware content handling.
- Evidence comparison instead of blindly accepting customer claims.
- Grounded RAG answers with source references.
- Explicit insufficient-evidence handling.
- Ticket duplicate detection.
- Privacy-conscious processing.
- Conversation-based escalation tracking.
- Session isolation and language context management.

For deployment, replace development credentials with secure secrets, restrict service exposure, and configure production-grade access controls.

The services in the documented local setup bind to `127.0.0.1` and are intended for local development.

## 14. Limitations and Future Improvements

Potential improvements include:

- Further optimization of local LLM inference speed.
- More extensive live multilingual integration testing.
- Improved memory management for translation models.
- Expanded document-format support.
- More extensive end-to-end testing across all six tasks.
- Production deployment with secure authentication and monitoring.
- Improved observability and centralized logging.

## 15. Conclusion

The Integrated AI Customer Service Chatbot combines six independent support capabilities into one coordinated application.

It provides knowledge-grounded question answering, evidence analysis, automated ticket handling, sentiment-aware escalation, and multilingual customer interaction.

The modular architecture allows each task to be maintained and tested independently while supporting a unified customer-facing experience.

The recorded consolidated development test snapshot contains **226 passed tests, 0 failed tests, and 1 skipped test**.

---

## 16. Quick Start Reference

For convenience, the complete local startup sequence is summarized below.

| Terminal | Component | Command |
|---|---|---|
| 1 | Ollama | `ollama serve` |
| 2 | Task 4 | Start Uvicorn on port `8000` |
| 3 | Task 2 | Start Uvicorn on port `8001` |
| 4 | Task 3 | Start Uvicorn on port `8002` |
| 5 | Task 1 | Set `KB_API_KEY`, then start Uvicorn on port `8003` |
| 6 | Streamlit | Run `src\main.py` on port `8501` |

Open:

```text
http://localhost:8501
```

**The Streamlit chatbot is the main customer-facing entry point for the integrated system.**