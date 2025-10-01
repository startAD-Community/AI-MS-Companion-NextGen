# AI-Powered MS Companion - Environment Variables

## 🚀 Complete Environment Variables List for Railway Deployment

### **Core Django Settings** (REQUIRED)
```bash
# Environment
ENVIRONMENT=production
DEBUG=False

# Security
SECRET_KEY=your-super-secret-key-here-32-characters-minimum
ENCRYPTION_KEY=your-32-character-encryption-key-here

# Hosts
ALLOWED_HOSTS=*.railway.app,*.up.railway.app,healthcheck.railway.app,nextgen-production1.up.railway.app,yourdomain.com,localhost,127.0.0.1

# Database (Railway provides DATABASE_URL automatically)
# DATABASE_URL=postgresql://user:password@host:port/database
# OR manual configuration:
DB_ENGINE=django.db.backends.postgresql
DB_NAME=railway
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=your_postgres_host
DB_PORT=5432
DB_SSLMODE=prefer
```

### **File Storage - MinIO** (REQUIRED)
```bash
# MinIO Configuration (Railway MinIO Service)
MINIO_BROWSER_REDIRECT_URL=https://${{Console.RAILWAY_PUBLIC_DOMAIN}}
MINIO_PRIVATE_ENDPOINT=http://${{MINIO_PRIVATE_HOST}}:${{MINIO_PRIVATE_PORT}}
MINIO_PRIVATE_HOST=${{RAILWAY_PRIVATE_DOMAIN}}
MINIO_PRIVATE_PORT=9000
MINIO_PUBLIC_ENDPOINT=https://${{MINIO_PUBLIC_HOST}}:${{MINIO_PUBLIC_PORT}}
MINIO_PUBLIC_HOST=${{RAILWAY_PUBLIC_DOMAIN}}
MINIO_PUBLIC_PORT=443
MINIO_ROOT_PASSWORD=gc37ifYFq5b6RfYLRRqSdNtMQA6kSpr8jaTCDq7jFL6AgkTO
MINIO_ROOT_USER=q8bcxaUcPX4rRc7AyQFC42R2RJmaQQRQ
PORT=${{MINIO_PRIVATE_PORT}}

# Django MinIO Settings
MINIO_ENDPOINT=${{MINIO_PUBLIC_ENDPOINT}}
MINIO_ACCESS_KEY=${{MINIO_ROOT_USER}}
MINIO_SECRET_KEY=${{MINIO_ROOT_PASSWORD}}
MINIO_BUCKET_NAME=ms-companion-files
MINIO_USE_HTTPS=True
```

### **Cache & Background Tasks - Redis** (REQUIRED)
```bash
# Redis Configuration (Railway Redis Service)
REDIS_URL=redis://username:password@host:port/1
CELERY_BROKER_URL=redis://username:password@host:port/0
CELERY_RESULT_BACKEND=redis://username:password@host:port/0
```

### **Email Service** (REQUIRED)
```bash
# SendGrid Configuration
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your_sendgrid_api_key
DEFAULT_FROM_EMAIL=noreply@yourdomain.com

# Alternative: SMTP Configuration
# EMAIL_HOST=smtp.gmail.com
# EMAIL_PORT=587
# EMAIL_USE_TLS=True
# EMAIL_HOST_USER=your_email@gmail.com
# EMAIL_HOST_PASSWORD=your_app_password
```

### **AI Services** (REQUIRED)
```bash
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# LangChain Configuration
LANGCHAIN_API_KEY=your_langchain_api_key_here
LANGCHAIN_PROJECT=ms-companion
LANGCHAIN_TRACING_V2=True
```

### **Monitoring & Logging** (RECOMMENDED)
```bash
# Sentry Error Tracking
SENTRY_DSN=your_sentry_dsn_here
SENTRY_ENVIRONMENT=production

# Logging Level
LOG_LEVEL=INFO
```

### **Security & Compliance** (REQUIRED)
```bash
# CORS Settings
CORS_ALLOWED_ORIGINS=https://nextgen-production1.up.railway.app,https://*.railway.app,https://*.up.railway.app
CORS_ALLOW_CREDENTIALS=True

# CSRF Settings
CSRF_TRUSTED_ORIGINS=https://nextgen-production1.up.railway.app,https://*.railway.app,https://*.up.railway.app

# Session Security
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE=Lax
CSRF_COOKIE_SECURE=True
CSRF_COOKIE_HTTPONLY=True

# Content Security
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

### **Development Only** (NOT FOR PRODUCTION)
```bash
# Development Settings
ENVIRONMENT=development
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
SECRET_KEY=django-insecure-dev-key-only
ENCRYPTION_KEY=dev-encryption-key-32-chars
```

## 🚀 Railway Deployment Setup

### **1. Required Railway Addons:**
- **PostgreSQL** - Database
- **Redis** - Cache & Celery
- **MinIO** - File Storage

### **2. Environment Variables in Railway:**
1. Go to your Railway project dashboard
2. Click on your service
3. Go to "Variables" tab
4. Add all the required variables above

### **3. Quick Setup Commands:**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway add postgresql
railway add redis
railway add minio
railway deploy

# Set environment variables
railway variables set ENVIRONMENT=production
railway variables set DEBUG=False
# ... (set all other variables)
```

## 🔧 Django Settings Integration

### **MinIO Integration in settings.py:**
```python
# Add to your settings.py
if os.getenv('MINIO_ENDPOINT'):
    DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
    AWS_ACCESS_KEY_ID = os.getenv('MINIO_ACCESS_KEY')
    AWS_SECRET_ACCESS_KEY = os.getenv('MINIO_SECRET_KEY')
    AWS_STORAGE_BUCKET_NAME = os.getenv('MINIO_BUCKET_NAME', 'ms-companion-files')
    AWS_S3_ENDPOINT_URL = os.getenv('MINIO_ENDPOINT')
    AWS_S3_USE_SSL = os.getenv('MINIO_USE_HTTPS', 'True').lower() == 'true'
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
```

## 📋 Environment Variables Checklist

### **✅ Required for Production:**
- [ ] `ENVIRONMENT=production`
- [ ] `DEBUG=False`
- [ ] `SECRET_KEY` (32+ characters)
- [ ] `ENCRYPTION_KEY` (32 characters)
- [ ] `ALLOWED_HOSTS` (your domains)
- [ ] `DATABASE_URL` (Railway provides)
- [ ] `REDIS_URL` (Railway provides)
- [ ] `MINIO_*` variables (Railway provides)
- [ ] `EMAIL_*` variables (SendGrid)
- [ ] `OPENAI_API_KEY`
- [ ] `LANGCHAIN_API_KEY`

### **✅ Recommended for Production:**
- [ ] `SENTRY_DSN`
- [ ] `CORS_ALLOWED_ORIGINS`
- [ ] Security headers

### **❌ Never in Production:**
- [ ] `DEBUG=True`
- [ ] `SECRET_KEY=django-insecure-*`
- [ ] Development keys

## 🚨 Security Notes

1. **Never commit** environment variables to version control
2. **Use strong, unique** keys for production
3. **Rotate keys** regularly
4. **Monitor** for exposed secrets
5. **Use Railway's** built-in secret management

## 💰 Cost Optimization

### **Railway Services:**
- **Web App**: $5/month
- **PostgreSQL**: $5/month
- **Redis**: $5/month
- **MinIO**: $5/month
- **Total**: ~$20/month

### **External Services:**
- **SendGrid**: $15/month (100k emails)
- **OpenAI**: $10-100/month (usage-based)
- **Sentry**: $0-26/month (free tier available)
- **Total**: ~$25-141/month

### **Grand Total**: ~$45-161/month
