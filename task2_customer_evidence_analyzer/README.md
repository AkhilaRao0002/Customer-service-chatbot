# Customer Evidence Analyzer



## 1. Overview



The Customer Evidence Analyzer is a FastAPI application that processes customer messages and supporting evidence, such as screenshots, invoices, product images, and PDF documents.



It uses OCR to extract available information and compares the extracted evidence with the customer's message. When information is missing, conflicting, or difficult to read, the application can request clarification rather than inventing values.



## 2. Features



\- \*\*OCR processing:\*\* Extracts text from supported images and PDFs.

\- \*\*Evidence extraction:\*\* Identifies available order IDs, dates, amounts, product information, and other relevant details.

\- \*\*Evidence comparison:\*\* Detects inconsistencies and identifies missing or unverified information.

\- \*\*Image-quality checks:\*\* Detects blurry images and requests clearer evidence when necessary.

\- \*\*File validation:\*\* Rejects unsupported, empty, oversized, or invalid uploads.

\- \*\*Security checks:\*\* Detects suspicious instruction-like text in extracted content.

\- \*\*Background processing:\*\* Returns a job ID when analysis takes longer than the configured waiting period.

\- \*\*Job status:\*\* Allows clients to retrieve processing status and completed results.

\- \*\*Safe logging:\*\* Avoids writing customer messages directly to application logs.

\- \*\*File retention:\*\* Supports automatic deletion of expired uploaded files.



## 3. Technology Stack



\- Python 3.12

\- FastAPI

\- Uvicorn

\- Tesseract OCR

\- Pytesseract

\- Pillow

\- OpenCV

\- PyMuPDF

\- Pytest

\- HTTPX



## 4. Project Structure



```text

customer\_evidence\_analyzer/

├── app/

│   ├── api/

│   │   └── evidence.py

│   ├── \_\_init\_\_.py

│   ├── main.py

│   ├── ocr.py

│   ├── evidence\_extractor.py

│   ├── evidence\_comparator.py

│   ├── security.py

│   └── retention.py

├── data/

│   └── uploads/

├── frontend/

├── tests/

├── requirements.txt

└── README.md

```



## 5. Prerequisites



Install Python 3.12 and the Tesseract OCR engine.



The application must be able to locate the Tesseract executable. Check the configured path in `app/ocr.py` and update it if Tesseract is installed elsewhere.



## 6. Installation



Open PowerShell in the project directory.



Create a virtual environment if one does not already exist:



```powershell

python -m venv venv

```



Activate it:



```powershell

.\\venv\\Scripts\\Activate.ps1

```



Install dependencies:



```powershell

python -m pip install -r requirements.txt

```



## 7. Run the Application



Start the development server:



```powershell

python -m uvicorn app.main:app --reload

```



Open the following address in a browser:



\- Application: http://127.0.0.1:8000

\- Interactive API documentation: http://127.0.0.1:8000/docs



## 8. API Endpoints



### Analyze customer evidence



\*\*Method:\*\* `POST`



\*\*Endpoint:\*\* `/evidence/analyze`



Submit a customer message and an evidence file using multipart form data.



Expected form fields:



\- `message`: Customer's message.

\- `file`: The uploaded evidence file.



The response contains the analysis result when processing finishes within the request's waiting period. Longer-running requests may return a job ID.



### Check background job status



\*\*Method:\*\* `GET`



\*\*Endpoint:\*\* `/evidence/jobs/{job\_id}`



Replace `{job\_id}` with the ID returned when processing is queued. The endpoint provides the available job status, result, and notification information.



## 9. Run the Tests



Run the complete automated test suite:



```powershell

python -m pytest -v

```



The tests cover file validation, OCR, evidence extraction, evidence comparison, blurry images, suspicious instruction detection, background jobs, file retention, and safe logging.



## 10. File Retention



The application supports a configurable upload-retention period through the `UPLOAD\_RETENTION\_HOURS` environment variable.



For example, to configure a 24-hour retention period in PowerShell:



```powershell

$env:UPLOAD\_RETENTION\_HOURS = "24"

```



Expired uploaded files are checked automatically every 15 minutes while the application is running. Files currently being processed are protected from deletion. The retention duration is configurable through the `UPLOAD_RETENTION_HOURS` environment variable.



## 11. Security and Limitations



\- Extracted document text must be treated as untrusted input.

\- Missing values must not be fabricated.

\- Conflicting evidence should be flagged for clarification.

\- Customer and payment information must not be exposed in application logs.

\- Uploaded files must be validated before processing.

\- Suspicious-text detection uses heuristics and cannot identify every possible prompt-injection attempt.

\- File validation is not a substitute for antivirus scanning or sandboxing.

\- Background job status is held in application memory; it may not survive a server restart.

\- Production deployment requires appropriate authentication, access controls, monitoring, and secure storage.



## 12. Current Test Status

The latest complete test run reported **38 passed in 6.49 seconds**.

Run the tests again after making code or configuration changes to verify the current result.

```powershell
python -m pytest -v
```
