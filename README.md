# Banking AI Agent

A **production-ready, privacy-preserving, explainable AI system** for banking queries with modular architecture, powered by **Google Gemini** and your own CSV data.

## 🌟 Features

### Core Capabilities
- **Three Query Types**:
  - `exact_lookup`: Fetch specific customer details from your CSV
  - `aggregate`: Dynamic aggregation (sum, avg, min, max, count, top-N)
  - `semantic`: Descriptive queries using hybrid RAG with Google Gemini

- **Dynamic Intent Detection**: Powered by Google Gemini - no keyword hardcoding
- **Your Own Data**: Works with any CSV file - auto-detects column types
- **Structured Pipeline Logs**: JSON logs + human-readable responses
- **Multi-language Support**: Auto-detect and respond in same language

### Privacy & Security
- **PII Protection**: Microsoft Presidio for masking sensitive fields
- **Guardrails**: Google Gemini-powered safety checks
- **Reversible Masking**: Safe restoration of approved data
- **Field-level Security**: Block sensitive fields (Aadhaar, PAN, etc.)

## 🚀 Quick Start with Your CSV

### 1. Get Google API Key
```bash
# Get your free API key from Google AI Studio
# https://makersuite.google.com/app/apikey
```

### 2. Setup
```bash
# Clone and install
git clone <repository-url>
cd banking-ai-agent
pip install -r requirements.txt

# Configure your data
cp .env.example .env
# Edit .env:
#   GOOGLE_API_KEY=your_google_api_key_here
#   CSV_DATA_PATH=./data/your_file.csv
```

### 3. Add Your Data
```bash
# Copy your CSV file
cp your_data.csv ./data/your_data.csv

# Ingest and build index
python run.py --mode ingest --csv ./data/your_data.csv --build-index
```

### 4. Start Using
```bash
# Command Line Interface
python run.py --mode cli

# Web Interface  
python run.py --mode streamlit

# REST API
python run.py --mode api
```

## 📊 Example Usage with Your Data

### Works with Any CSV Structure
```csv
Customer_Name,Email,Balance,City,Age
John Doe,john@email.com,150000,Mumbai,30
Jane Smith,jane@email.com,200000,Delhi,28
```

### Example Queries
```bash
# Exact lookup
"What is the balance of John Doe?"
→ "Customer John Doe has a balance of ₹150,000"

# Aggregation
"What is the total balance of all customers?"
→ "The total balance is ₹350,000.00 across 2 records"

# Smart filtering
"What is the average balance in Mumbai?"
→ "The average balance is ₹150,000.00 across 1 records"

# Semantic queries (powered by Google Gemini)
"Tell me about the customer demographics"
→ Intelligent analysis of your data
```

## 🔧 Configuration for Google Gemini

### Environment Variables (.env)
```bash
# Google Configuration
GOOGLE_API_KEY=your_google_api_key_here
LLM_PROVIDER=google
LLM_MODEL=gemini-1.5-pro

# Your Data
CSV_DATA_PATH=./data/your_customer_data.csv

# Optional: HuggingFace for embeddings
HF_API_TOKEN=your_huggingface_token_here
EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
```



# CSV_SETUP_GUIDE.md
# CSV Setup Guide for Banking AI Agent

## Quick Start with Your CSV File

### 1. Prepare Your CSV File

The Banking AI Agent can work with any CSV file containing customer or banking data. Here's how to prepare it:

#### Recommended Column Names (but not required):
- **Name columns**: `Full_Name`, `Customer_Name`, `Name`, `Client_Name`
- **Balance columns**: `Balance`, `Account_Balance`, `Amount`, `Salary`
- **Contact columns**: `Email`, `Phone`, `Mobile`, `Contact`
- **ID columns**: `Account_Number`, `Customer_ID`, `IFSC_Code`, `Account_ID`
- **Other columns**: `Age`, `City`, `State`, `Account_Type`, etc.

#### Example CSV Structure:
```csv
Full_Name,Email,Phone,Account_Number,Balance,Age,City
John Doe,john@email.com,9876543210,1234567890,150000,30,Mumbai
Jane Smith,jane@email.com,9876543211,1234567891,200000,28,Delhi
```

### 2. Setup Instructions

1. **Place your CSV file** in the project directory
2. **Update the .env file** with your CSV path:
   ```bash
   CSV_DATA_PATH=./data/your_file_name.csv
   ```
3. **Add your Google API key** to .env:
   ```bash
   GOOGLE_API_KEY=your_actual_google_api_key_here
   ```

### 3. Run the Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Copy your CSV to the data folder
cp your_file.csv ./data/your_file.csv

# Update .env file
nano .env  # Edit CSV_DATA_PATH and GOOGLE_API_KEY

# Ingest your data and build index
python run.py --mode ingest --csv ./data/your_file.csv --build-index

# Start using the system
python run.py --mode cli
```

### 4. Getting Google API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Click "Create API key"
3. Copy the key and add it to your `.env` file
4. That's it! The system will use Google Gemini for intent classification and semantic responses.

### 5. Example Queries for Your Data

Once setup, you can ask questions like:
- `"What is the balance of John Doe?"` (exact lookup)
- `"What is the total balance of all customers?"` (aggregation)  
- `"Show me customers with balance over 100000"` (semantic/filtering)
- `"What is the average age of customers in Mumbai?"` (aggregation with filters)

### 6. Auto-Detection Features

The system automatically detects:
- **Column types** (names, balances, contacts, IDs)
- **Data types** (numeric vs text)
- **Best columns** for aggregation operations
- **Potential matches** using fuzzy string matching

### 7. Troubleshooting

**CSV not loading?**
```bash
# Check if file exists
ls -la ./data/your_file.csv

# Check the logs
python run.py --mode cli
# Look for "Loaded X records from CSV" message
```

**No FAISS index?**
```bash
# Rebuild the index
python run.py --mode ingest --build-index
```

**Google API not working?**
```bash
# Test your API key
python -c "import google.generativeai as genai; genai.configure(api_key='YOUR_KEY'); print('API key works!')"
```

**Column not found errors?**
- The system will auto-suggest similar column names
- Check the log messages for detected column types
- Update your queries to match actual column names

### 8. Advanced CSV Features

#### Multiple Name Columns
If you have multiple name fields (first_name, last_name), the system will search across all of them.

#### Custom Column Mapping
You can hint the system about your columns by using descriptive names:
- `customer_balance` → Will be detected as a balance column
- `client_email` → Will be detected as a contact column  
- `account_id` → Will be detected as an ID column

#### Large CSV Files
For files over 10,000 records:
- The FAISS index building may take a few minutes
- Consider filtering your data if queries are slow
- The system handles up to 100,000 records efficiently

### 9. Sample Queries to Test

Replace names/values with data from your actual CSV:

```bash
# Test exact lookup
"What is the balance of [NAME_FROM_YOUR_CSV]?"

# Test aggregation
"What is the sum of balances for all customers?"

# Test filtered aggregation  
"What is the average balance of customers in [CITY_FROM_YOUR_CSV]?"

# Test semantic query
"Tell me about the customer demographics in our database"
```

That's it! Your Banking AI Agent is ready to work with your CSV data and Google Gemini.




# docker-compose.yml
version: '3.8'

services:
  banking-ai-agent:
    build: .
    ports:
      - "8000:8000"  # FastAPI
      - "8501:8501"  # Streamlit
    environment:
      - HF_API_TOKEN=${HF_API_TOKEN}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - postgres
      - redis
    
  postgres:
    image: postgres:15
    environment:
      - POSTGRES_DB=banking_ai
      - POSTGRES_USER=banking_user
      - POSTGRES_PASSWORD=banking_pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:

# Dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    software-properties-common \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Download spacy model
RUN python -m spacy download en_core_web_sm

# Copy application code
COPY . .

# Create directories
RUN mkdir -p data logs cache

# Expose ports
EXPOSE 8000 8501

# Default command
CMD ["python", "run.py", "--mode", "api"]

# README.md
# Banking AI Agent

A **production-ready, privacy-preserving, explainable AI system** for banking queries with modular architecture.

## 🌟 Features

### Core Capabilities
- **Three Query Types**:
  - `exact_lookup`: Fetch specific customer details (IFSC, email, account, name)
  - `aggregate`: Dynamic aggregation (sum, avg, min, max, count, top-N)
  - `semantic`: Descriptive queries using hybrid RAG

- **Dynamic Intent Detection**: No keyword hardcoding, powered by LLM
- **Structured Pipeline Logs**: JSON logs + human-readable responses
- **Multi-language Support**: Auto-detect and respond in same language

### Privacy & Security
- **PII Protection**: Microsoft Presidio for masking sensitive fields
- **Guardrails**: LlamaGuard for pre/post query filtering  
- **Reversible Masking**: Safe restoration of approved data
- **Field-level Security**: Block sensitive fields (Aadhaar, PAN, etc.)

### Advanced Features
- **Query History**: SQLite/Postgres storage with conversation continuity
- **Explainable AI**: Complete pipeline transparency
- **Hybrid RAG**: FAISS + semantic search with context ranking
- **Performance Optimization**: Caching, batching, retry logic
- **Multi-interface**: CLI, Streamlit Web UI, FastAPI REST API

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│   User Input    │───▶│  Guardrails  │───▶│ PII Protection  │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                     │
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│ Final Response  │◀───│ PII Restore  │◀───│ Intent Classify │
└─────────────────┘    └──────────────┘    └─────────────────┘
                                                     │
┌─────────────────┐    ┌──────────────┐    ┌─────────────────┐
│ Post Guardrail  │◀───│   Response   │◀───│ Query Execution │
│     Check       │    │  Generation  │    │  (RAG/Lookup)   │
└─────────────────┘    └──────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone <repository-url>
cd banking-ai-agent

# Install dependencies
pip install -r requirements.txt

# Download spacy model
python -m spacy download en_core_web_sm

# Setup environment
cp .env.example .env
# Edit .env with your API tokens
```

### 2. Data Preparation

```bash
# Ingest sample data
python run.py --mode ingest --csv sample_data.csv --build-index

# Or ingest your own CSV
python run.py --mode ingest --csv your_data.csv --build-index
```

### 3. Run the System

```bash
# Command Line Interface
python run.py --mode cli

# Web Interface (Streamlit)
python run.py --mode streamlit

# REST API Server
python run.py --mode api
```

### 4. Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up --build

# Access interfaces:
# API: http://localhost:8000
# Streamlit: http://localhost:8501
# API Docs: http://localhost:8000/docs
```

## 📊 Example Usage

### Exact Lookup Query
```bash
Query: "What is the balance of Siya Salvi?"

Response: "Customer Siya Salvi has a balance of ₹122,000"

Pipeline Log:
{
  "intent": "exact_lookup",
  "masked_query": "What is the balance of <PERSON_abc123>?",
  "execution_details": {
    "results": [{"Full_Name": "Siya Salvi", "balance": 122000}]
  },
  "guardrail_status": "SAFE"
}
```

### Aggregate Query
```bash
Query: "What is the sum of balances for Siya Salvi and Anya Chana?"

Response: "The total balance is ₹212,000.00 across 2 records."

Pipeline Log:
{
  "intent": "aggregate",
  "aggregation_details": {
    "operation": "sum",
    "target_column": "balance",
    "filters": ["Siya Salvi", "Anya Chana"]
  },
  "retrieval_results": [
    {"Full_Name": "Siya Salvi", "balance": 122000},
    {"Full_Name": "Anya Chana", "balance": 90000}
  ]
}
```

### Semantic Query
```bash
Query: "Tell me about banking policies"

Response: "Based on the available information: Our banking policies cover account management, transaction limits, and customer service standards..."
```

## 🔧 Configuration

### Environment Variables (.env)
```bash
# API Tokens
HF_API_TOKEN=your_huggingface_token
OPENAI_API_KEY=your_openai_key_optional

# Models
LLM_MODEL=openai/gpt-oss-120b
EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2

# Paths
FAISS_INDEX_PATH=./data/faiss_index
DATABASE_PATH=./data/banking_queries.db
CSV_DATA_PATH=./data/customer_data.csv

# Privacy
PRESIDIO_ENTITIES=PERSON,EMAIL_ADDRESS,PHONE_NUMBER,CREDIT_CARD,IBAN_CODE

# Performance
MAX_QUERY_LENGTH=500
CACHE_SIZE=1000
```

## 🔒 Security Features

### PII Protection
- **Automatic Detection**: Person names, emails, phone numbers, account numbers
- **Reversible Masking**: `<PERSON_abc123>` placeholders with secure mapping
- **Field-level Control**: Block sensitive fields like Aadhaar, full PAN numbers

### Guardrails
- **Pre-check**: Query safety validation before processing
- **Post-check**: Response safety validation before delivery
- **Pattern Blocking**: Regex patterns for suspicious content
- **LlamaGuard Integration**: Advanced safety classification

### Access Control
- **API Authentication**: Bearer token validation
- **Session Management**: User session tracking and isolation
- **Audit Logging**: Complete query history with timestamps

## 📈 Performance

### Optimization Features
- **FAISS Indexing**: Millisecond vector similarity search
- **Query Caching**: LRU cache for frequent queries
- **Batch Processing**: Efficient embedding generation
- **Connection Pooling**: Database connection optimization

### Monitoring
- **Execution Metrics**: Response time, intent distribution
- **Error Tracking**: Comprehensive error logging
- **Health Checks**: Component status monitoring

## 🧪 Testing

### Run Tests
```bash
# Unit tests
python -m pytest tests/

# Integration tests
python -m pytest tests/integration/

# Load testing
python tests/load_test.py
```

### Example Test Queries
```bash
# Test exact lookup
python run.py --mode cli
> What is the balance of John Doe?

# Test aggregation
> What is the average balance of all customers?

# Test semantic
> Explain banking transaction limits

# Test PII protection
> What is the credit card number of Jane Smith?
```

## 🚀 Production Deployment

### Docker Production
```bash
# Production build
docker build -t banking-ai-agent:prod .

# Deploy with orchestration
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes
```bash
# Deploy to Kubernetes
kubectl apply -f k8s/

# Monitor deployment
kubectl get pods -l app=banking-ai-agent
```

### Environment Setup
- **Database**: PostgreSQL for production, SQLite for development
- **Caching**: Redis for query caching and session storage
- **Monitoring**: Prometheus + Grafana for metrics
- **Logging**: ELK stack for centralized logging

## 📚 API Documentation

### REST API Endpoints

#### Process Query
```http
POST /query
Authorization: Bearer <token>
Content-Type: application/json

{
  "query": "What is the balance of John Doe?",
  "user_session": "user_123",
  "include_debug": true
}
```

#### Get History
```http
GET /history/{session_id}?limit=10
Authorization: Bearer <token>
```

#### Health Check
```http
GET /health
```

### Response Format
```json
{
  "original_query": "What is the balance of John Doe?",
  "intent": "exact_lookup",
  "masked_query": "What is the balance of <PERSON_abc123>?",
  "execution_details": {...},
  "guardrail_status": "SAFE",
  "final_response": "Customer John Doe has a balance of ₹250,000",
  "timestamp": "2024-01-15T10:30:00Z",
  "execution_time_ms": 245.67
}
```

## 🤝 Contributing

### Development Setup
```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Pre-commit hooks
pre-commit install

# Run linting
flake8 .
black .
isort .
```

### Code Structure
```
banking-ai-agent/
├── app.py              # Main application controller
├── config.py           # Configuration management  
├── utils.py            # Utility functions
├── pii_protection.py   # PII masking/unmasking
├── intent_classifier.py # LLM-based intent detection
├── rag.py              # RAG system with FAISS
├── guardrails.py       # Safety checks
├── embedding.py        # Embedding generation
├── ingest.py           # Data ingestion pipeline
├── ui_streamlit.py     # Streamlit web interface
├── api.py              # FastAPI REST API
├── run.py              # Main runner script
├── requirements.txt    # Python dependencies
├── Dockerfile          # Container definition
├── docker-compose.yml  # Multi-service deployment
└── README.md          # This file
```

## 🐛 Troubleshooting

### Common Issues

#### Agent Initialization Failed
```bash
# Check API tokens
echo $HF_API_TOKEN

# Verify model access
python -c "from transformers import pipeline; print('HF connection OK')"

# Check file permissions
ls -la data/
```

#### FAISS Index Not Found
```bash
# Rebuild index
python run.py --mode ingest --build-index

# Check index files
ls -la data/faiss_index*
```

#### PII Detection Issues
```bash
# Install language model
python -m spacy download en_core_web_sm

# Test PII detection
python -c "from pii_protection import PIIProtector; p = PIIProtector(['PERSON']); print(p.mask_pii('John Doe'))"
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Hugging Face** for transformer models and inference API
- **Microsoft Presidio** for PII detection and anonymization
- **FAISS** for efficient vector similarity search
- **Streamlit** for rapid web interface development
- **FastAPI** for high-performance API framework

---

## 📞 Support

For support, please:
1. Check the [Troubleshooting](#-troubleshooting) section
2. Search existing [GitHub Issues](link-to-issues)
3. Create a new issue with detailed reproduction steps
4. Join our [Discord community](link-to-discord)

**Built with ❤️ for secure and explainable banking AI**



