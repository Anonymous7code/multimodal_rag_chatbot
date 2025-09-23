# Deployment Guide

Complete guide for deploying the Multimodal RAG Chatbot in various environments.

## Deployment Options

### 1. Docker Compose (Recommended)
### 2. Kubernetes
### 3. Cloud Platforms
### 4. Manual Installation

---

## Docker Compose Deployment

### Prerequisites
- Docker 20.10+
- Docker Compose v2.0+
- 4GB RAM minimum
- 20GB disk space

### Quick Deployment

```bash
# Clone repository
git clone https://github.com/your-repo/multimodal-rag-chatbot.git
cd multimodal-rag-chatbot

# Configure environment
cp backend/.env.example backend/.env
nano backend/.env  # Add your API keys

# Deploy
docker-compose up -d
```

### Production Deployment

```bash
# Use production compose file
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Environment Configuration

Create `backend/.env`:
```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here

# Optional
OPENAI_API_KEY=your_openai_api_key_here
OLLAMA_BASE_URL=http://ollama:11434

# Database
CHROMA_DB_PATH=/app/data/chroma_db
COLLECTION_NAME=multimodal_rag

# Performance
MAX_CONCURRENT_REQUESTS=10
REQUEST_TIMEOUT=300

# Security
SECRET_KEY=your_super_secret_key_change_in_production
ALLOWED_ORIGINS=["http://localhost:8501"]

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
```

### Production Docker Compose

Create `docker-compose.prod.yml`:
```yaml
version: '3.8'

services:
  app:
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
      - LOG_LEVEL=WARNING
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health/"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: ./frontend
    ports:
      - "80:8501"
    environment:
      - API_BASE_URL=http://app:8000
    depends_on:
      - app
    restart: unless-stopped

  redis:
    restart: unless-stopped
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru

  ollama:
    restart: unless-stopped
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

### SSL/TLS Setup

Use Nginx as reverse proxy:

Create `nginx.conf`:
```nginx
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/ssl/certs/your-cert.pem;
    ssl_certificate_key /etc/ssl/private/your-key.pem;

    # Frontend
    location / {
        proxy_pass http://frontend:8501;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Backend API
    location /api/ {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket support for Streamlit
    location /_stcore/stream {
        proxy_pass http://frontend:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
}
```

Add to `docker-compose.prod.yml`:
```yaml
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
      - ./ssl:/etc/ssl
    depends_on:
      - app
      - frontend
    restart: unless-stopped
```

---

## Kubernetes Deployment

### Prerequisites
- Kubernetes 1.20+
- kubectl configured
- Ingress controller
- Persistent volumes

### Namespace and ConfigMap

Create `k8s/namespace.yaml`:
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: rag-chatbot
```

Create `k8s/configmap.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: rag-config
  namespace: rag-chatbot
data:
  ENVIRONMENT: "production"
  LOG_LEVEL: "INFO"
  CHROMA_DB_PATH: "/app/data/chroma_db"
  OLLAMA_BASE_URL: "http://ollama:11434"
```

### Secrets

Create `k8s/secrets.yaml`:
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: rag-secrets
  namespace: rag-chatbot
type: Opaque
data:
  GEMINI_API_KEY: <base64-encoded-key>
  OPENAI_API_KEY: <base64-encoded-key>
  SECRET_KEY: <base64-encoded-secret>
```

### Persistent Volumes

Create `k8s/pv.yaml`:
```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: chroma-pv
spec:
  capacity:
    storage: 10Gi
  accessModes:
    - ReadWriteOnce
  hostPath:
    path: /data/chroma-db
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: chroma-pvc
  namespace: rag-chatbot
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 10Gi
```

### Deployments

Create `k8s/backend-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-backend
  namespace: rag-chatbot
spec:
  replicas: 2
  selector:
    matchLabels:
      app: rag-backend
  template:
    metadata:
      labels:
        app: rag-backend
    spec:
      containers:
      - name: backend
        image: your-registry/rag-backend:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: rag-config
        - secretRef:
            name: rag-secrets
        volumeMounts:
        - name: chroma-storage
          mountPath: /app/data
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /api/v1/health/
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health/
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: chroma-storage
        persistentVolumeClaim:
          claimName: chroma-pvc
```

Create `k8s/frontend-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-frontend
  namespace: rag-chatbot
spec:
  replicas: 1
  selector:
    matchLabels:
      app: rag-frontend
  template:
    metadata:
      labels:
        app: rag-frontend
    spec:
      containers:
      - name: frontend
        image: your-registry/rag-frontend:latest
        ports:
        - containerPort: 8501
        env:
        - name: API_BASE_URL
          value: "http://rag-backend:8000"
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
```

### Services

Create `k8s/services.yaml`:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: rag-backend
  namespace: rag-chatbot
spec:
  selector:
    app: rag-backend
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP
---
apiVersion: v1
kind: Service
metadata:
  name: rag-frontend
  namespace: rag-chatbot
spec:
  selector:
    app: rag-frontend
  ports:
  - port: 8501
    targetPort: 8501
  type: ClusterIP
```

### Ingress

Create `k8s/ingress.yaml`:
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: rag-ingress
  namespace: rag-chatbot
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
  - hosts:
    - your-domain.com
    secretName: rag-tls
  rules:
  - host: your-domain.com
    http:
      paths:
      - path: /api
        pathType: Prefix
        backend:
          service:
            name: rag-backend
            port:
              number: 8000
      - path: /
        pathType: Prefix
        backend:
          service:
            name: rag-frontend
            port:
              number: 8501
```

### Deployment Commands

```bash
# Apply all configurations
kubectl apply -f k8s/

# Check status
kubectl get pods -n rag-chatbot

# View logs
kubectl logs -f deployment/rag-backend -n rag-chatbot

# Scale deployment
kubectl scale deployment rag-backend --replicas=3 -n rag-chatbot
```

---

## Cloud Platform Deployment

### AWS ECS

#### Task Definition
```json
{
  "family": "rag-chatbot",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "your-account.dkr.ecr.region.amazonaws.com/rag-backend:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENVIRONMENT",
          "value": "production"
        }
      ],
      "secrets": [
        {
          "name": "GEMINI_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:rag-secrets"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/rag-chatbot",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

### Google Cloud Run

```yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: rag-backend
  annotations:
    run.googleapis.com/ingress: all
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: "10"
        run.googleapis.com/cpu-throttling: "false"
        run.googleapis.com/memory: "2Gi"
        run.googleapis.com/cpu: "1000m"
    spec:
      containers:
      - image: gcr.io/project-id/rag-backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: GEMINI_API_KEY
          valueFrom:
            secretKeyRef:
              name: rag-secrets
              key: gemini-api-key
        resources:
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

### Azure Container Instances

```yaml
apiVersion: 2019-12-01
location: eastus
name: rag-chatbot
properties:
  containers:
  - name: backend
    properties:
      image: your-registry.azurecr.io/rag-backend:latest
      resources:
        requests:
          cpu: 1
          memoryInGb: 2
      ports:
      - port: 8000
      environmentVariables:
      - name: ENVIRONMENT
        value: production
      - name: GEMINI_API_KEY
        secureValue: your-api-key
  - name: frontend
    properties:
      image: your-registry.azurecr.io/rag-frontend:latest
      resources:
        requests:
          cpu: 0.5
          memoryInGb: 1
      ports:
      - port: 8501
      environmentVariables:
      - name: API_BASE_URL
        value: http://localhost:8000
  osType: Linux
  ipAddress:
    type: Public
    ports:
    - protocol: tcp
      port: 8000
    - protocol: tcp
      port: 8501
type: Microsoft.ContainerInstance/containerGroups
```

---

## Manual Installation

### System Requirements
- Ubuntu 20.04+ / CentOS 8+ / Windows 10+
- Python 3.11+
- 8GB RAM recommended
- 50GB disk space
- NVIDIA GPU (optional, for local models)

### Ubuntu/Debian Installation

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and dependencies
sudo apt install python3.11 python3.11-venv python3-pip -y
sudo apt install build-essential libmagic1 tesseract-ocr poppler-utils -y

# Install Redis
sudo apt install redis-server -y
sudo systemctl enable redis-server
sudo systemctl start redis-server

# Install Ollama (optional)
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull llama3.1

# Create application user
sudo useradd -m -s /bin/bash ragbot
sudo su - ragbot

# Clone and setup
git clone https://github.com/your-repo/multimodal-rag-chatbot.git
cd multimodal-rag-chatbot

# Backend setup
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
nano .env  # Add your configuration

# Create data directories
mkdir -p data/chroma_db logs

# Start backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 &

# Frontend setup (new terminal)
cd ../frontend
pip install -r ../requirements.txt
streamlit run streamlit_app.py --server.port 8501 &
```

### Systemd Services

Create `/etc/systemd/system/rag-backend.service`:
```ini
[Unit]
Description=RAG Chatbot Backend
After=network.target redis.service

[Service]
Type=simple
User=ragbot
WorkingDirectory=/home/ragbot/multimodal-rag-chatbot/backend
Environment=PATH=/home/ragbot/multimodal-rag-chatbot/backend/venv/bin
ExecStart=/home/ragbot/multimodal-rag-chatbot/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Create `/etc/systemd/system/rag-frontend.service`:
```ini
[Unit]
Description=RAG Chatbot Frontend
After=network.target rag-backend.service

[Service]
Type=simple
User=ragbot
WorkingDirectory=/home/ragbot/multimodal-rag-chatbot/frontend
Environment=PATH=/home/ragbot/multimodal-rag-chatbot/backend/venv/bin
ExecStart=/home/ragbot/multimodal-rag-chatbot/backend/venv/bin/streamlit run streamlit_app.py --server.port 8501
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start services:
```bash
sudo systemctl enable rag-backend rag-frontend
sudo systemctl start rag-backend rag-frontend
```

---

## Monitoring and Logging

### Prometheus Metrics

Add to `docker-compose.monitoring.yml`:
```yaml
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
```

### Log Aggregation

ELK Stack configuration:
```yaml
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.5.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

  logstash:
    image: docker.elastic.co/logstash/logstash:8.5.0
    volumes:
      - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf

  kibana:
    image: docker.elastic.co/kibana/kibana:8.5.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
```

---

## Backup and Recovery

### Database Backup
```bash
# Backup ChromaDB
docker exec rag-backend tar -czf /tmp/chroma-backup.tar.gz /app/data/chroma_db
docker cp rag-backend:/tmp/chroma-backup.tar.gz ./backups/

# Restore ChromaDB
docker cp ./backups/chroma-backup.tar.gz rag-backend:/tmp/
docker exec rag-backend tar -xzf /tmp/chroma-backup.tar.gz -C /app/data/
```

### Automated Backups
```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups"

# Create backup
docker exec rag-backend tar -czf /tmp/chroma-${DATE}.tar.gz /app/data/chroma_db
docker cp rag-backend:/tmp/chroma-${DATE}.tar.gz ${BACKUP_DIR}/

# Upload to S3 (optional)
aws s3 cp ${BACKUP_DIR}/chroma-${DATE}.tar.gz s3://your-bucket/backups/

# Cleanup old backups
find ${BACKUP_DIR} -name "chroma-*.tar.gz" -mtime +7 -delete
```

Add to crontab:
```bash
0 2 * * * /path/to/backup.sh
```

---

## Troubleshooting

### Common Issues

**Container won't start**
```bash
# Check logs
docker logs rag-backend
docker logs rag-frontend

# Check resources
docker stats
```

**Database connection issues**
```bash
# Check ChromaDB
docker exec rag-backend ls -la /app/data/chroma_db
docker exec rag-backend python -c "import chromadb; print('OK')"
```

**Model loading issues**
```bash
# Check Ollama
curl http://localhost:11434/api/tags

# Check Gemini API
curl -H "Authorization: Bearer $GEMINI_API_KEY" https://generativelanguage.googleapis.com/v1/models
```

### Performance Tuning

**Memory optimization**
```yaml
deploy:
  resources:
    limits:
      memory: 2G
    reservations:
      memory: 1G
```

**CPU optimization**
```yaml
deploy:
  resources:
    limits:
      cpus: '2.0'
    reservations:
      cpus: '1.0'
```

**Disk optimization**
```bash
# Use SSD for ChromaDB
mount /dev/nvme0n1 /app/data

# Enable compression
docker run --storage-opt size=20G your-image
```

---

## Security Checklist

- [ ] Change default passwords and secrets
- [ ] Enable HTTPS/TLS encryption
- [ ] Configure firewall rules
- [ ] Set up authentication
- [ ] Enable audit logging
- [ ] Regular security updates
- [ ] Backup encryption
- [ ] Network segmentation
- [ ] Resource limits
- [ ] Input validation

## Production Checklist

- [ ] Environment configuration
- [ ] SSL/TLS certificates
- [ ] Database backups
- [ ] Monitoring setup
- [ ] Log aggregation
- [ ] Health checks
- [ ] Load balancing
- [ ] Auto-scaling
- [ ] Disaster recovery
- [ ] Documentation update