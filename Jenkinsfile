pipeline {
    agent any

    environment {
        AWS_REGION = 'ap-southeast-2'
        COMPOSE_PROJECT_NAME = 'nebula-mission-control-devops'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Backend Tests') {
            steps {
                sh '''
                    docker run --rm \
                      -v "$PWD:/workspace" \
                      -w /workspace \
                      python:3.12-slim \
                      sh -c "pip install --quiet -r backend/requirements.txt pytest && pytest -q backend/tests"
                '''
            }
        }

        stage('Build Docker Images') {
            steps {
                sh '''
                    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
                    ECR_REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

                    docker build \
                      -t "$ECR_REGISTRY/nebula-backend:$BUILD_NUMBER" \
                      -t "$ECR_REGISTRY/nebula-backend:latest" \
                      ./backend

                    docker build \
                      -t "$ECR_REGISTRY/nebula-frontend:$BUILD_NUMBER" \
                      -t "$ECR_REGISTRY/nebula-frontend:latest" \
                      ./frontend
                '''
            }
        }

        stage('Push Images to ECR') {
            steps {
                sh '''
                    ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
                    ECR_REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

                    aws ecr get-login-password --region "$AWS_REGION" | \
                      docker login --username AWS --password-stdin "$ECR_REGISTRY"

                    docker push "$ECR_REGISTRY/nebula-backend:$BUILD_NUMBER"
                    docker push "$ECR_REGISTRY/nebula-backend:latest"
                    docker push "$ECR_REGISTRY/nebula-frontend:$BUILD_NUMBER"
                    docker push "$ECR_REGISTRY/nebula-frontend:latest"
                '''
            }
        }

        stage('Deploy with Docker Compose') {
            steps {
                sh '''
                    if [ -f /etc/nebula.env ]; then
                        cp /etc/nebula.env .env
                    fi

                    docker compose up -d --build
                    docker compose ps
                '''
            }
        }

        stage('Verify Deployment') {
            steps {
                sh '''
                    for i in $(seq 1 30); do
                        if curl -fsS http://localhost/api/health; then
                            echo
                            curl -fsSI http://localhost
                            exit 0
                        fi
                        sleep 2
                    done

                    docker compose ps
                    docker compose logs --tail=100 backend
                    exit 1
                '''
            }
        }
    }

    post {
        success {
            echo 'Nebula Mission Control pipeline completed successfully.'
        }
        failure {
            echo 'Nebula Mission Control pipeline failed. Check the stage logs above.'
        }
    }
}
