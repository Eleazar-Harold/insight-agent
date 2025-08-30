# Insight-Agent

An AI-powered customer feedback analysis service built with FastAPI and deployed on Google Cloud Platform.

## 🚀 Features

- **Sentiment Analysis**: Analyze customer feedback for positive, negative, or neutral sentiment
- **Cloud-Native**: Built for Google Cloud Platform with Cloud Run, Cloud SQL, and Artifact Registry
- **Scalable**: Auto-scaling infrastructure with load balancing
- **Secure**: VPC networking, Secret Manager integration, and private database connections
- **CI/CD**: Automated deployment with Cloud Build and GitHub Actions

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Client Apps   │───▶│   Cloud Run     │───▶│   Cloud SQL     │
│                 │    │   (FastAPI)     │    │   (PostgreSQL)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │ Artifact        │
                       │ Registry        │
                       │ (Docker Images) │
                       └─────────────────┘
```

## 📁 Project Structure

```
insight-agent/
├── app/                    # Application code
│   ├── main.py            # FastAPI application
│   ├── requirements.txt   # Python dependencies
│   ├── Dockerfile         # Container configuration
│   └── tests/             # Test files (to be created)
├── terraform/             # Infrastructure as Code
│   ├── main.tf           # Main Terraform configuration
│   ├── variables.tf      # Variable definitions
│   ├── outputs.tf        # Output values
│   └── terraform.tfvars  # Variable values (to be configured)
├── .github/workflows/     # GitHub Actions CI/CD
│   └── deploy.yml        # Deployment workflow
├── cloudbuild.yaml        # Google Cloud Build configuration
└── README.md             # This file
```

## 🛠️ Setup Instructions

### Prerequisites

- Google Cloud Platform account with billing enabled
- Google Cloud CLI installed and configured
- Docker installed locally
- Python 3.11+
- Terraform 1.0+

### Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd insight-agent
   ```

2. **Set up Python environment**
   ```bash
   cd app
   pip install -r requirements.txt
   ```

3. **Run the application locally**
   ```bash
   python main.py
   ```

4. **Test the API**
   ```bash
   curl -X POST "http://localhost:8080/analyze" \
        -H "Content-Type: application/json" \
        -d '{"text": "This product is amazing!", "metadata": {}}'
   ```

### Cloud Deployment

1. **Configure Terraform variables**
   ```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
   # Edit terraform.tfvars with your values
   ```

2. **Initialize and apply Terraform**
   ```bash
   terraform init
   terraform plan
   terraform apply
   ```

3. **Deploy via Cloud Build**
   ```bash
   gcloud builds submit --config cloudbuild.yaml
   ```

## 🔧 Configuration

### Environment Variables

- `DATABASE_URL`: PostgreSQL connection string
- `ENVIRONMENT`: Deployment environment (dev/staging/prod)
- `PORT`: Application port (default: 8080)

### Terraform Variables

- `project_id`: GCP Project ID
- `region`: GCP Region (default: us-central1)
- `environment`: Environment name (default: prod)
- `db_password`: Database password

## 📊 API Documentation

### Health Check
```http
GET /health
```

### Analyze Feedback
```http
POST /analyze
Content-Type: application/json

{
  "text": "Customer feedback text here",
  "metadata": {
    "source": "web",
    "category": "product"
  }
}
```

**Response:**
```json
{
  "analysis": {
    "sentiment": "positive",
    "word_count": 5,
    "positive_indicators": 1,
    "negative_indicators": 0
  },
  "confidence": 0.6,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Get Analysis History
```http
GET /analyses?limit=10&offset=0&sentiment=positive
```

**Response:**
```json
[
  {
    "id": 1,
    "text": "This product is amazing and I love it!",
    "sentiment": "positive",
    "confidence": 0.8,
    "created_at": "2024-01-01T12:00:00Z"
  }
]
```

## 🧪 Testing

Run tests locally:
```bash
make test
```

Or with coverage:
```bash
make test-cov
```

## 🛠️ Development

### Setup Development Environment
```bash
make setup-dev
```

### Code Quality
```bash
make format    # Format code with black
make lint      # Lint code with flake8
```

### Database Migrations
```bash
make migrate           # Run migrations
make migrate-create    # Create new migration
```

## 🔒 Security

- VPC networking with private subnets
- Cloud SQL with private IP only
- Secret Manager for sensitive data
- Service account with minimal permissions
- HTTPS enforcement

## 📈 Monitoring

- Cloud Logging integration
- Health checks and probes
- Auto-scaling based on demand
- Error tracking and alerting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create an issue in the GitHub repository
- Check the API documentation at `/docs` when running locally
- Review Cloud Logging for application logs
