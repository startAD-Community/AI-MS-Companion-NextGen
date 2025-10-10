# 🚀 Railway Environment Variables - Quick Reference

## **Copy & Paste Ready for Railway Dashboard**

### **Core Settings** (REQUIRED)
```
ENVIRONMENT=production
DEBUG=False
SECRET_KEY=your-super-secret-key-here-32-characters-minimum
ENCRYPTION_KEY=your-32-character-encryption-key-here
ALLOWED_HOSTS=*.railway.app,*.up.railway.app,healthcheck.railway.app,nextgen-production1.up.railway.app,yourdomain.com
```

### **MinIO File Storage** (REQUIRED)
```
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
MINIO_ENDPOINT=${{MINIO_PUBLIC_ENDPOINT}}
MINIO_ACCESS_KEY=${{MINIO_ROOT_USER}}
MINIO_SECRET_KEY=${{MINIO_ROOT_PASSWORD}}
MINIO_BUCKET_NAME=ms-companion-files
MINIO_USE_HTTPS=True
```

### **Email Service** (REQUIRED)
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your_sendgrid_api_key
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
```

### **AI Services** (REQUIRED)
```
OPENAI_API_KEY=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
LANGCHAIN_API_KEY=your_langchain_api_key_here
LANGCHAIN_PROJECT=ms-companion
LANGCHAIN_TRACING_V2=True
```

### **Security** (RECOMMENDED)
```
CORS_ALLOWED_ORIGINS=https://nextgen-production1.up.railway.app,https://*.railway.app,https://*.up.railway.app
CSRF_TRUSTED_ORIGINS=https://nextgen-production1.up.railway.app,https://*.railway.app,https://*.up.railway.app
CORS_ALLOW_CREDENTIALS=True
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
CSRF_COOKIE_SECURE=True
CSRF_COOKIE_HTTPONLY=True
SECURE_SSL_REDIRECT=True
```

### **Monitoring** (OPTIONAL)
```
SENTRY_DSN=your_sentry_dsn_here
SENTRY_ENVIRONMENT=production
LOG_LEVEL=INFO
```

## **Railway Auto-Provided Variables** (Don't Set Manually)
- `DATABASE_URL` - PostgreSQL connection
- `REDIS_URL` - Redis connection  
- `RAILWAY_PUBLIC_DOMAIN` - Your app domain
- `RAILWAY_PRIVATE_DOMAIN` - Internal domain
- `PORT` - Application port

## **Quick Setup Steps:**
1. **Add Services**: PostgreSQL + Redis + MinIO
2. **Copy Variables**: Paste the above into Railway Variables
3. **Update Values**: Replace placeholder values with real ones
4. **Deploy**: Push to trigger deployment

## **Cost**: ~$20/month (Railway services only)
