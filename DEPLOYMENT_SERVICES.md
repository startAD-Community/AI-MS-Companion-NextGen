# AI-Powered MS Companion - Deployment Services Guide

## 🚀 Required Services for Production Deployment

### 1. **Database Service** (REQUIRED)
- **PostgreSQL** (Recommended for production)
- **Alternative**: MySQL, but PostgreSQL is preferred for Django
- **Railway**: PostgreSQL addon available
- **Environment Variables**:
  ```
  DB_ENGINE=django.db.backends.postgresql
  DB_NAME=your_database_name
  DB_USER=your_username
  DB_PASSWORD=your_password
  DB_HOST=your_host
  DB_PORT=5432
  DB_SSLMODE=prefer
  ```

### 2. **Cache Service** (RECOMMENDED)
- **Redis** (Recommended for production)
- **Alternative**: Memcached, but Redis is preferred
- **Railway**: Redis addon available
- **Environment Variables**:
  ```
  REDIS_URL=redis://username:password@host:port/db
  ```

### 3. **Background Task Processing** (RECOMMENDED)
- **Celery** with Redis broker
- **For**: AI processing, email sending, data analysis
- **Environment Variables**:
  ```
  CELERY_BROKER_URL=redis://username:password@host:port/0
  CELERY_RESULT_BACKEND=redis://username:password@host:port/0
  ```

### 4. **File Storage** (REQUIRED)
- **MinIO** (Self-hosted S3-compatible storage on Railway)
- **Alternative**: AWS S3, Google Cloud Storage, Azure Blob
- **For**: User uploads, voice recordings, documents
- **Environment Variables**:
  ```
  MINIO_BROWSER_REDIRECT_URL=https://${{Console.RAILWAY_PUBLIC_DOMAIN}}
  MINIO_PRIVATE_ENDPOINT=http://${{MINIO_PRIVATE_HOST}}:${{MINIO_PRIVATE_PORT}}
  MINIO_PRIVATE_HOST=${{RAILWAY_PRIVATE_DOMAIN}}
  MINIO_PRIVATE_PORT=9000
  MINIO_PUBLIC_ENDPOINT=https://${{MINIO_PUBLIC_HOST}}:${{MINIO_PUBLIC_PORT}}
  MINIO_PUBLIC_HOST=${{RAILWAY_PUBLIC_DOMAIN}}
  MINIO_PUBLIC_PORT=443
  MINIO_ROOT_PASSWORD=your_minio_password
  MINIO_ROOT_USER=your_minio_username
  PORT=${{MINIO_PRIVATE_PORT}}
  ```

### 5. **Email Service** (REQUIRED)
- **SendGrid** (Recommended)
- **Alternative**: AWS SES, Mailgun, SMTP
- **For**: User verification, notifications, alerts
- **Environment Variables**:
  ```
  EMAIL_HOST=smtp.sendgrid.net
  EMAIL_PORT=587
  EMAIL_USE_TLS=True
  EMAIL_HOST_USER=apikey
  EMAIL_HOST_PASSWORD=your_sendgrid_api_key
  DEFAULT_FROM_EMAIL=noreply@yourdomain.com
  ```

### 6. **AI Services** (REQUIRED)
- **OpenAI API** (Required for AI features)
- **LangChain** (Required for AI orchestration)
- **Environment Variables**:
  ```
  OPENAI_API_KEY=your_openai_api_key
  LANGCHAIN_API_KEY=your_langchain_api_key
  LANGCHAIN_PROJECT=ms-companion
  LANGCHAIN_TRACING_V2=True
  ```

### 7. **Monitoring & Logging** (RECOMMENDED)
- **Sentry** (Error tracking)
- **Railway** (Built-in logging)
- **Environment Variables**:
  ```
  SENTRY_DSN=your_sentry_dsn
  ```

## 🏗️ Railway Deployment Services

### **Required Addons:**
1. **PostgreSQL** - Database
2. **Redis** - Cache & Celery broker

### **Optional Addons:**
1. **Sentry** - Error monitoring
2. **Upstash Redis** - Alternative Redis provider

## 🔧 Environment Configuration

### **Production Environment Variables:**
```bash
# Core Django
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=your-super-secret-key-here
ALLOWED_HOSTS=*.railway.app,yourdomain.com

# Database
DB_ENGINE=django.db.backends.postgresql
DB_NAME=railway
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=your_postgres_host
DB_PORT=5432
DB_SSLMODE=prefer

# Cache & Celery
REDIS_URL=redis://username:password@host:port/1
CELERY_BROKER_URL=redis://username:password@host:port/0
CELERY_RESULT_BACKEND=redis://username:password@host:port/0

# File Storage
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_STORAGE_BUCKET_NAME=your_bucket
AWS_S3_REGION_NAME=us-east-1

# Email
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your_sendgrid_key
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# AI Services
OPENAI_API_KEY=your_openai_key
LANGCHAIN_API_KEY=your_langchain_key
LANGCHAIN_PROJECT=ms-companion
LANGCHAIN_TRACING_V2=True

# Security
ENCRYPTION_KEY=your-32-character-encryption-key
```

## 📊 Service Dependencies

### **Critical Path:**
1. **Database** → **Web App** → **Cache** → **AI Services**

### **Optional but Recommended:**
1. **File Storage** → **User Uploads**
2. **Email Service** → **User Verification**
3. **Background Tasks** → **AI Processing**
4. **Monitoring** → **Error Tracking**

## 💰 Cost Estimation (Monthly)

### **Railway:**
- **Web App**: $5-20/month
- **PostgreSQL**: $5-15/month
- **Redis**: $5-10/month

### **External Services:**
- **OpenAI API**: $10-100/month (usage-based)
- **SendGrid**: $15-50/month
- **AWS S3**: $1-10/month (usage-based)
- **Sentry**: $0-26/month (free tier available)

### **Total Estimated Cost: $40-230/month**

## 🚀 Quick Start Commands

### **1. Deploy to Railway:**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway add postgresql
railway add redis
railway deploy
```

### **2. Set Environment Variables:**
```bash
# Set all required environment variables in Railway dashboard
# or use Railway CLI:
railway variables set ENVIRONMENT=production
railway variables set DEBUG=False
# ... (set all other variables)
```

### **3. Run Migrations:**
```bash
railway run python manage.py migrate
railway run python manage.py createsuperuser
```

## 🔍 Health Checks

### **Service Health Endpoints:**
- **Database**: `/admin/` (Django admin)
- **Cache**: Internal Django cache test
- **AI Services**: Internal API health check
- **Email**: Test email sending

### **Monitoring:**
- **Railway Dashboard**: Built-in metrics
- **Sentry**: Error tracking and performance
- **Custom Health Check**: `/health/` endpoint (to be implemented)
