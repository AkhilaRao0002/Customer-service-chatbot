# Support Ticket Automation

## 1. Project Overview

Support Ticket Automation is a Python-based application built using FastAPI that converts customer support conversations into structured support tickets.

The system extracts relevant information, identifies missing details, calculates ticket priority, routes tickets to appropriate support teams and agents, detects duplicate issues, monitors Service Level Agreements (SLAs), and generates privacy-masked handoff summaries.

## 2. Key Features

- **Automated Ticket Extraction:** Extracts customer details, order IDs, products, issues, contact information, and evidence from customer conversations.
- **LLM Integration:** Uses Ollama with the Llama 3 model for structured information extraction, with a rule-based fallback.
- **Missing Information Detection:** Identifies missing ticket fields and generates follow-up questions.
- **Priority Calculation:** Determines ticket priority using severity, sentiment, waiting time, customer impact, and SLA status.
- **Intelligent Ticket Routing:** Routes tickets based on issue category, team skills, availability, workload, and business hours.
- **Agent-Level Assignment:** Assigns tickets to eligible agents based on skills, availability, business hours, and current workload.
- **Duplicate Detection:** Identifies duplicate tickets and groups related issues.
- **SLA Management:** Calculates deadlines using business hours, weekends, holidays, and configurable SLA rules.
- **Automatic SLA Monitoring:** Periodically checks active tickets, issues warnings at 75% of the SLA target, and escalates breached tickets.
- **Privacy Protection:** Masks common email addresses, phone numbers, payment-card numbers, and labelled passwords in handoff summaries.
- **Handoff Summaries:** Generates concise, privacy-aware summaries for support teams.
- **REST API:** Provides endpoints for ticket creation, SLA tracking, SLA configuration, and handoff summaries.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Core programming language |
| FastAPI | REST API development |
| Pydantic | Request validation and data models |
| Ollama | Local LLM integration |
| Llama 3 | Language model for information extraction |
| Pytest | Automated testing |
| Uvicorn | ASGI application server |

## 4. Project Structure

```text
support_ticket_automation/
├── app/
│   ├── main.py
│   ├── models.py
│   ├── extraction.py
│   ├── llm_extraction.py
│   ├── priority.py
│   ├── routing.py
│   ├── duplicates.py
│   ├── sla.py
│   └── privacy.py
├── tests/
│   └── test_core.py
├── venv/
├── README.md
└── requirements.txt
```

## 5. Installation and Setup

### Prerequisites

- Python 3.12 or a compatible version
- pip
- Ollama installed locally
- Llama 3 model downloaded through Ollama

### Step 1: Create a Virtual Environment

Open PowerShell in the project directory and run:

```powershell
python -m venv venv
```

### Step 2: Activate the Virtual Environment

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### Step 4: Download the LLM Model

```powershell
ollama pull llama3
```

Ensure Ollama is running before using LLM-based extraction. The application can use its rule-based fallback if LLM extraction is unavailable.

## 6. Running the Application

Start the FastAPI server from the project root:

```powershell
uvicorn app.main:app --reload
```

Once the server starts, access the following URLs:

| Resource | URL |
|---|---|
| API Home | http://127.0.0.1:8000/ |
| Swagger UI | http://127.0.0.1:8000/docs |
| Health Check | http://127.0.0.1:8000/health |

Use Swagger UI to inspect endpoint schemas and submit test requests.

## 7. API Endpoints

| HTTP Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Returns the API home response |
| GET | `/health` | Checks application health |
| POST | `/tickets` | Creates a ticket from a customer conversation |
| GET | `/tickets/{ticket_id}/sla` | Retrieves the ticket's SLA status |
| GET | `/tickets/{ticket_id}/handoff` | Retrieves a privacy-masked handoff summary |
| PUT | `/sla/rules` | Updates an SLA target for a priority level |

## 8. SLA Management

The application defines SLA targets for different priority levels.

| Priority | Default SLA Target |
|---|---:|
| Critical | 60 business minutes |
| High | 240 business minutes |
| Medium | 480 business minutes |
| Low | 1,440 business minutes |

SLA calculations account for configured business hours, weekends, and holidays.

The monitoring process checks active tickets periodically. It marks tickets as approaching their SLA limit at 75% of the target and escalates tickets when their deadlines are breached.

SLA targets can be updated through the `PUT /sla/rules` endpoint. Runtime changes can also update the deadlines of existing tickets.

## 9. Privacy and Security

The application includes privacy masking for common sensitive information in handoff summaries, including:

- Email addresses
- Phone numbers
- Payment-card numbers
- Explicitly labelled passwords and secret codes

**Note:** Pattern-based masking may not identify every sensitive-data format. Production deployments should add authentication, authorization, secure storage, comprehensive data masking, and appropriate audit logging.

## 10. Testing

Run the automated test suite from the project root:

```powershell
python -m pytest -v
```

The current core test suite contains **22 automated tests** covering:

1. Sensitive-data masking in handoff summaries.
2. SLA breach escalation.
3. Duplicate ticket detection.
4. Prevention of escalation for resolved tickets.
5. Handling of unavailable support teams.
6. Fallback routing when a specialist is unavailable.
7. After-hours routing behavior.
8. SLA deadline calculation across weekends.
9. Configured holiday handling.
10. Runtime SLA changes for new tickets.
11. Grouping of related issues.
12. Separation of unrelated issues.
13. SLA warnings at 75% of the target.
14. Runtime SLA changes for existing tickets.
15. Detection of missing mandatory information.
16. Follow-up questions for missing order IDs.
17. API responses for incomplete tickets.
18. Keeping incomplete tickets in the waiting-for-customer state.
19. Routing tickets to the eligible team with the lowest workload.
20. Routing delivery tickets to the Orders Team.
21. Assigning tickets to the eligible agent with the lowest workload.
22. Handling unavailable agents when no eligible fallback team is available.

**Latest test result:** 22 passed, 0 failed.

Deprecation warnings remain for the current FastAPI event handlers and test-client dependencies. These warnings do not cause the current tests to fail.

## 11. Limitations and Future Improvements

- Replace in-memory ticket storage with a persistent database.
- Persist SLA configuration across application restarts.
- Add authentication and role-based authorization.
- Add notification mechanisms for SLA warnings and escalations.
- Expand automated testing for persistence, additional API integration scenarios, and failure recovery.
- Improve privacy masking and add security auditing.
- Add structured logging and monitoring for production deployment.

## 12. Conclusion

Support Ticket Automation streamlines customer support workflows by combining structured information extraction, ticket prioritization, team and agent routing, duplicate detection, SLA monitoring, escalation, and privacy-aware handoff summaries in a single API-based application.