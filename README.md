# Integrated AI Customer Service Chatbot

An integrated, multilingual AI-powered customer service platform that automates knowledge retrieval, customer evidence analysis, support ticket management, sentiment detection, escalation, and customer communication.

The application combines six task modules into one customer-facing chatbot using Python, Streamlit, FastAPI, Ollama, Llama 3, Retrieval-Augmented Generation (RAG), and IndicTrans2.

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
   - Task 1 maintains the knowledge source used by the knowledge retrieval workflow.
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

The repository is organized into six task modules and supporting LLM/NLP projects.

```text
GEN---AI-course/
│
├── .gitattributes
├── .gitignore
├── README.md
│
├── LLM/
│   └── End-To-End-Gemini-Project-main/
│
├── NLP/
│   └── NLP_bot/
│
├── customer_service_chatbot_LLM/
│   ├── src/
│   │   ├── main.py
│   │   ├── indic_translator.py
│   │   ├── knowledge_retriever.py
│   │   └── ...
│   ├── models/
│   │   └── indictrans2/
│   ├── dataset/
│   ├── translation_package_check/
│   ├── README.md
│   ├── requirements.txt
│   └── requirements-frozen.txt
│
├── task1_kb_pipeline/
│   ├── app/
│   ├── data/
│   ├── final_knowledge_base/
│   │   ├── documents/
│   │   └── quality_tests/
│   ├── sample_knowledge_base/
│   ├── tests/
│   └── requirements-frozen.txt
│
├── task2_customer_evidence_analyzer/
│   ├── app/
│   ├── data/
│   ├── tests/
│   ├── README.md
│   ├── requirements.txt
│   └── requirements-frozen.txt
│
├── task3_support_ticket_automation/
│   ├── app/
│   ├── tests/
│   ├── README.md
│   ├── requirements.txt
│   └── requirements-frozen.txt
│
├── task4_rag_knowledge_assistant/
│   ├── app/
│   ├── data/
│   ├── frontend/
│   ├── tests/
│   ├── requirements.txt
│   └── requirements-frozen.txt
│
├── task5_sentiment_escalation/
│   ├── app/
│   └── tests/
│
└── task6_multilingual_chatbot/
    ├── src/
    ├── tests/
    └── requirements.txt
```

**Note:** This is a high-level representation. Individual modules contain additional source files and configuration files.

Virtual environments, Python caches, local session databases, ZIP archives, and selected large model-weight files are excluded from the repository. Each developer must create their own virtual environments and install the required dependencies.

## 5. Prerequisites

The project is designed to run locally on Windows.

### Required software

- Windows 10 or Windows 11
- Python
- pip
- Git (if cloning the repository)
- Ollama
- Llama 3 model
- Tesseract OCR for OCR-based evidence processing

The development environment used Python 3.12 for several task environments. The integrated chatbot environment was also tested with Python 3.14.

Check installed versions:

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

Each task and the integrated chatbot can use its own Python virtual environment.

The repository does not include virtual environments. Create them locally.

### Requirements file reference

| Component | Requirements file |
|---|---|
| Integrated chatbot | `customer_service_chatbot_LLM/requirements.txt` |
| Integrated chatbot frozen dependencies | `customer_service_chatbot_LLM/requirements-frozen.txt` |
| Task 1 | `task1_kb_pipeline/requirements-frozen.txt` |
| Task 2 | `task2_customer_evidence_analyzer/requirements.txt` |
| Task 2 frozen dependencies | `task2_customer_evidence_analyzer/requirements-frozen.txt` |
| Task 3 | `task3_support_ticket_automation/requirements.txt` |
| Task 3 frozen dependencies | `task3_support_ticket_automation/requirements-frozen.txt` |
| Task 4 | `task4_rag_knowledge_assistant/requirements.txt` |
| Task 4 frozen dependencies | `task4_rag_knowledge_assistant/requirements-frozen.txt` |
| Task 6 | `task6_multilingual_chatbot/requirements.txt` |
| NLP chatbot | `NLP/NLP_bot/Data/requirements.txt` |
| LLM example | `LLM/End-To-End-Gemini-Project-main/requirements.txt` |

Task 5 does not have a separate requirements file. Its dependencies must be provided by the environment used for the integrated application.

### Example: Set up Task 4

From the repository root:

```powershell
Set-Location ".\task4_rag_knowledge_assistant"

python -m venv venv

.\venv\Scripts\python.exe -m pip install --upgrade pip

.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Example: Set up the integrated chatbot

From the repository root:

```powershell
Set-Location ".\customer_service_chatbot_LLM"

python -m venv venv

.\venv\Scripts\python.exe -m pip install --upgrade pip

.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Repeat the appropriate setup process for the other tasks using their respective requirements files.

For reproducible dependency installation, the frozen requirements files can be used where available. The requirements files are component-specific and should not be combined into one global dependency list.

If PowerShell prevents virtual-environment activation, execute commands using the virtual environment's Python executable directly:

```powershell
.\venv\Scripts\python.exe --version
```

## 7. Starting the Application

The system uses separate terminals for the backend services, Ollama, and the Streamlit interface.

Make sure the corresponding dependencies are installed before starting each service.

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

http://localhost:8501

Keep the required backend services and Ollama running while using the integrated application.

**Important:** The service commands assume the documented application entry points and local configuration are available. Verify the integrated chatbot's configured backend URLs and credentials if a service connection fails.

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

- http://127.0.0.1:8000/docs
- http://127.0.0.1:8001/docs
- http://127.0.0.1:8002/docs
- http://127.0.0.1:8003/docs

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
4. Identify important information such as reference numbers, dates, amounts, course names, and payment information.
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

Run tests from the repository root using the Python executable from the corresponding virtual environment.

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

Task 5 tests are located in `task5_sentiment_escalation/tests/`.

Use the integrated chatbot environment if its dependencies are installed:

```powershell
Set-Location ".\task5_sentiment_escalation"

..\customer_service_chatbot_LLM\venv\Scripts\python.exe -m pytest -v
```

### Task 6

```powershell
Set-Location ".\task6_multilingual_chatbot"

.\venv\Scripts\python.exe -m pip install -r requirements.txt

.\venv\Scripts\python.exe -m pytest -v
```

### Python compilation check

From the integrated chatbot directory:

```powershell
Set-Location ".\customer_service_chatbot_LLM"

.\venv\Scripts\python.exe -m py_compile .\src\main.py
```

Compile the source directory:

```powershell
.\venv\Scripts\python.exe -m compileall .\src
```

### Historical consolidated test results

The recorded consolidated development test snapshot was:

| Task | Test files | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| Task 1 | 31 | 49 | 0 | 1 |
| Task 2 | 9 | 38 | 0 | 0 |
| Task 3 | 2 | 24 | 0 | 0 |
| Task 4 | 3 | 19 | 0 | 0 |
| Task 5 | 4 | 23 | 0 | 0 |
| Task 6 | 6 | 73 | 0 | 0 |
| **Total** | **55** | **226** | **0** | **1** |

The Task 4 suite was subsequently updated, and a focused regression run recorded 21 passing tests.

The single skipped test in the consolidated snapshot was a legacy Microsoft Word COM test.

These are recorded development results, not a claim that every live end-to-end scenario has been validated on every machine.

## 11. Example Usage

### Example 1 — Course enrollment

Customer:

> How can I enroll in a course?

Expected workflow:

1. Detect the request as a knowledge question.
2. Retrieve the course enrollment documentation.
3. Generate an answer supported by the retrieved content.
4. Return the answer with source references.

### Example 2 — Payment evidence

Customer:

> I paid for my course, but my dashboard is not activated.

The customer can submit an invoice or payment evidence.

Expected workflow:

1. Extract payment information.
2. Compare the evidence with the customer's statement.
3. Identify matching and missing information.
4. Return findings or request clarification.

### Example 3 — Support ticket

Customer:

> I am unable to access my course.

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

> My payment was deducted twice, and nobody has resolved my issue.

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

The recorded consolidated development test snapshot contains 226 passed tests, 0 failed tests, and 1 skipped test.

## 16. Quick Start Reference

### Required services

| Terminal | Component | Port |
|---|---|---:|
| 1 | Ollama | 11434 |
| 2 | Task 4 — RAG Knowledge Assistant | 8000 |
| 3 | Task 2 — Customer Evidence Analyzer | 8001 |
| 4 | Task 3 — Support Ticket Automation | 8002 |
| 5 | Task 1 — Knowledge Base Pipeline | 8003 |
| 6 | Integrated Streamlit Chatbot | 8501 |

### Startup commands

Start Ollama:

```powershell
ollama serve
```

Start the backend services from their respective task directories:

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

```powershell
$env:KB_API_KEY = "test-api-key"
.\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8003
```

Start the integrated chatbot:

```powershell
.\venv\Scripts\python.exe -m streamlit run .\src\main.py --server.port 8501
```

Open the application:

http://localhost:8501

---

**Repository:** https://github.com/AkhilaRao0002/Customer-service-chatbot
