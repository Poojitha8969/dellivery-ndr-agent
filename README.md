
# Dellivery NDR Rescue AI Agent

An AI-assisted Non-Delivery Report (NDR) rescue pilot designed to reduce failed delivery attempts and Return-to-Origin (RTO) costs through multilingual customer engagement, delivery reattempt coordination, and human support escalation.

## Project Overview

Failed Cash on Delivery (COD) deliveries create additional logistics costs and reduce delivery success rates. This project provides a prototype workflow to contact customers, identify delivery issues, and guide them toward resolution.

### Key Features

- Multilingual customer conversation handling
- Rule-based intent classification and response generation
- Delivery reattempt and time-slot handling
- Address correction and validation flow
- COD-to-prepaid conversion flow
- Customer opt-out handling using STOP
- Never-ordered and RTO handling
- Human takeover support
- Conversation history and timeline
- SQLite persistence
- FastAPI backend and Swagger API documentation
- Operations dashboard
- Mock TMS integration
- Evaluation hooks for conversation testing

## Architecture

```text
NDR Event Feed
     |
     v
TMS Client / Mock TMS
     |
     v
FastAPI Backend
     |
     v
Conversation & Intent Processing
     |
     +---- Delivery Slot Resolution
     |
     +---- Address Correction
     |
     +---- COD to Prepaid
     |
     +---- Opt-out / RTO Handling
     |
     v
TMS Write Operations
     |
     v
SQLite Conversation History
     |
     v
Operations Dashboard
     |
     +---- Metrics
     +---- Conversation Timeline
     +---- Human Takeover
```

## Technology Stack

- Python
- FastAPI
- SQLite
- HTML, CSS, JavaScript
- REST APIs
- Rule-based multilingual intent processing
- Mock Transport Management System (TMS)

## Project Structure

```text
dellivery-ndr-agent/
├── app/
│   ├── main.py
│   ├── agent.py
│   └── tms.py
├── dashboard/
├── docs/
├── .env.example
├── .gitignore
├── brand_config.json
├── Dockerfile
├── requirements.txt
└── README.md
```

## Local Setup

### Requirements

- Python 3.11 or later
- Git
- Windows, macOS, or Linux

### Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/dellivery-ndr-agent.git
cd dellivery-ndr-agent
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Activate it on macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your local environment file:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

The default configuration uses mock TMS mode for local development.

### Environment Configuration

| Variable | Description |
|---|---|
| TMS_BASE_URL | TMS API base URL |
| TMS_MODE | Mock or configured sandbox mode |
| TMS_API_KEY | Local or authorized TMS API key |
| ENABLE_EVAL_HOOKS | Enables evaluation endpoints |
| DATABASE_URL | SQLite database location |
| BRAND_CONFIG_PATH | Brand configuration file |

Never commit real API credentials or private environment files.

## Run the Application

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

Application:

http://127.0.0.1:8000

Swagger API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/poll | Poll and ingest NDR events |
| POST | /api/conversations | Start a conversation |
| GET | /api/conversations | List conversations |
| GET | /api/conversations/{cid} | Get conversation details |
| POST | /api/conversations/{cid}/messages | Process customer message |
| POST | /api/conversations/{cid}/takeover | Request human takeover |
| GET | /api/metrics | Get operational metrics |
| POST | /api/eval/conversations | Start evaluation conversation |

## Evaluation

The prototype has been evaluated using a 300-conversation test set.

Latest reported result:

- Passed: 286
- Failed: 14
- Evaluation accuracy: 95.33%

This score represents performance against the evaluation dataset. It is not a measured real-world delivery rescue rate.

Evaluation hooks are intended for controlled testing and should not be exposed in a production environment without appropriate access controls.

## Safety and Operational Considerations

- Customer opt-out requests must be respected.
- Never-ordered shipments should not be pushed into delivery reattempts.
- Address corrections require validation.
- Delivery promises must respect supported dates and time slots.
- TMS writes should use idempotency keys.
- Ambiguous write failures require reconciliation before retrying.
- Customer data and API credentials must not be exposed publicly.

## Current Limitations

This is a pilot implementation and not a production-ready delivery platform.

- Intent classification uses deterministic rules rather than a trained conversational model.
- Address extraction requires more robust structured validation.
- Date and delivery slot handling require additional production-grade validation.
- Automated reminder scheduling is not fully implemented.
- WhatsApp or SMS integrations are not included in the current web chat simulator.
- Production authentication, authorization, and PII controls need implementation.
- Real TMS integration requires valid sandbox or production credentials.
- Additional automated tests and failure-recovery scenarios are required.

## Future Enhancements

- Improved multilingual intent recognition
- Structured address collection and serviceability validation
- Automated reminder scheduling
- WhatsApp and SMS integration
- Production-grade TMS integration
- Human takeover operator assignment and audit trail
- Role-based dashboard access
- Monitoring, logging, and alerting
- Automated regression and integration testing

## Disclaimer

This repository contains a prototype developed for learning, evaluation, and demonstration purposes. It should not be used with real customer data or production delivery systems without security, reliability, privacy, and operational reviews.

## Author

Moutam Poojitha
