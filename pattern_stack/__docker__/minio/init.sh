#!/bin/bash
# MinIO initialization script
# Creates default buckets and sets up policies

set -e

# Wait for MinIO to be ready with proper health check
echo "Waiting for MinIO to be ready..."
MAX_RETRIES=30
RETRY_COUNT=0

until mc alias set local http://minio:9000 ${MINIO_ROOT_USER:-minioadmin} ${MINIO_ROOT_PASSWORD:-minioadmin} 2>/dev/null; do
    RETRY_COUNT=$((RETRY_COUNT+1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        echo "❌ Failed to connect to MinIO after $MAX_RETRIES attempts"
        exit 1
    fi
    echo "Waiting for MinIO... (attempt $RETRY_COUNT/$MAX_RETRIES)"
    sleep 2
done

echo "✅ MinIO is ready. Configuring..."

# Create default buckets
mc mb local/pattern-stack --ignore-existing
mc mb local/uploads --ignore-existing
mc mb local/backups --ignore-existing
mc mb local/test-data --ignore-existing

# Set bucket policies
# Public read for uploads bucket (example)
cat > /tmp/public-read-policy.json <<EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {"AWS": "*"},
            "Action": ["s3:GetObject"],
            "Resource": ["arn:aws:s3:::uploads/public/*"]
        }
    ]
}
EOF

# Apply policies (using anonymous command for public access)
mc anonymous set download local/uploads/public

# Create some test files
echo "Creating test files..."
echo "Hello from Pattern Stack!" | mc pipe local/pattern-stack/welcome.txt >/dev/null 2>&1
echo '{"service": "minio", "status": "initialized"}' | mc pipe local/pattern-stack/status.json >/dev/null 2>&1
echo "✅ Test files created"

# Set up lifecycle rules (optional - delete old files in test bucket)
cat > /tmp/lifecycle.json <<EOF
{
    "Rules": [
        {
            "ID": "delete-old-test-files",
            "Status": "Enabled",
            "Expiration": {
                "Days": 7
            }
        }
    ]
}
EOF

# mc ilm import local/test-data < /tmp/lifecycle.json
# Note: Lifecycle rules can be set up later if needed

# List all buckets
echo ""
echo "📦 Buckets created:"
mc ls local/

echo ""
echo "✨ MinIO initialization complete!"
