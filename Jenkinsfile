pipeline {
    agent any
    triggers { githubPush() }
    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false, description: 'Remove everything at the end')
        string(name: 'CLEANUP_DELAY', defaultValue: '5', description: 'Minutes to wait before cleanup')
    }
    environment {
        SERVICES = 'products orders frontend'
        TAG = "${env.BUILD_NUMBER}"
    }
    stages {
        stage('Code Fetch') {
            steps {
                script {
                    def s = checkout scm
                    echo "Repository: ${s.GIT_URL}"
                    echo "Branch: ${s.GIT_BRANCH}"
                    echo "Commit: ${s.GIT_COMMIT}"
                }
                sh 'git status && git log -1 --oneline && rm -rf reports'
            }
        }
        stage('Build') {
            agent { docker { image 'python:3.12-slim'; reuseNode true } }
            steps {
                sh '''
                    for s in $SERVICES; do
                        HOME=/tmp python -m venv .venv-$s
                        HOME=/tmp .venv-$s/bin/pip install -q pytest -r services/$s/requirements.txt
                        .venv-$s/bin/python -m py_compile services/$s/app.py
                    done
                '''
            }
        }
        stage('Unit Test') {
            agent { docker { image 'python:3.12-slim'; reuseNode true } }
            steps {
                sh '''
                    for s in $SERVICES; do
                        (cd services/$s && ../../.venv-$s/bin/python -m pytest -v -p no:cacheprovider --junitxml=../../reports/unit-$s.xml)
                    done
                '''
            }
            post { always { junit 'reports/unit-*.xml' } }
        }
        stage('Docker Images') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DU', passwordVariable: 'DP')]) {
                    sh '''
                        echo "$DP" | docker login -u "$DU" --password-stdin
                        for s in $SERVICES; do
                            docker build -t $DU/mini-shop-$s:$TAG -t $DU/mini-shop-$s:latest services/$s
                            docker push $DU/mini-shop-$s:$TAG
                            docker push $DU/mini-shop-$s:latest
                        done
                        docker logout
                    '''
                }
            }
        }
        stage('Functional Test') {
            steps {
                sh '''
                    docker compose -p ci up -d --build
                    mkdir -p reports/screenshots
                    docker run --rm --network ci_default -u $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":/w -w /w \
                      -e APP_URL=http://frontend:5000 -e SELENIUM_URL=http://selenium:4444 python:3.12-slim sh -c '
                        python -m venv /tmp/v && /tmp/v/bin/pip install -q pytest pytest-html selenium requests &&
                        /tmp/v/bin/python -c "
import time, requests
for url in (\\"http://selenium:4444/status\\", \\"http://frontend:5000/\\"):
    for _ in range(60):
        try:
            r = requests.get(url, timeout=3)
            if r.ok and \\"Service unavailable\\" not in r.text: break
        except requests.RequestException: pass
        time.sleep(2)
" &&
                        /tmp/v/bin/python -m pytest -v -p no:cacheprovider tests/functional \
                          --junitxml=reports/functional.xml --html=reports/functional.html --self-contained-html'
                '''
            }
            post {
                always {
                    junit 'reports/functional.xml'
                    archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
                    sh 'docker compose -p ci down -v'
                }
            }
        }
        stage('Deploy to Kubernetes') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DU', passwordVariable: 'DP')]) {
                    sh '''
                        kubectl get secret db-secret >/dev/null 2>&1 || \
                          kubectl create secret generic db-secret --from-literal=password=$(openssl rand -hex 16)
                        rm -rf rendered && mkdir rendered
                        for f in k8s/*.yaml; do sed "s/DOCKER_USER/$DU/g; s/IMAGE_TAG/$TAG/g" $f > rendered/$(basename $f); done
                        kubectl apply -f rendered/
                        for d in db $SERVICES; do kubectl rollout status deployment/$d --timeout=240s; done
                        kubectl get deploy,pods,svc,hpa,pv,pvc -o wide
                        curl -fsS http://$(minikube ip):30080/ | grep -q Keyboard
                    '''
                }
            }
        }
        stage('Monitoring') {
            steps {
                sh '''
                    kubectl apply -f monitoring/prometheus.yaml
                    kubectl apply -f monitoring/
                    for d in prometheus grafana kube-state-metrics; do kubectl -n monitoring rollout status deployment/$d --timeout=300s; done
                    kubectl -n monitoring get pods,svc
                '''
            }
        }
        stage('Cleanup') {
            when { expression { params.RUN_CLEANUP } }
            steps {
                sleep time: params.CLEANUP_DELAY.toInteger(), unit: 'MINUTES'
                sh '''
                    kubectl delete -f rendered/ --ignore-not-found
                    kubectl delete secret db-secret --ignore-not-found
                    kubectl delete -f monitoring/ --ignore-not-found
                    docker ps -aq --filter label=com.docker.compose.project=ci | xargs -r docker rm -f
                    docker images --format '{{.Repository}}:{{.Tag}}' | grep -E 'mini-shop|^ci-' | xargs -r docker rmi -f
                    kubectl get all,pv,pvc
                '''
            }
        }
    }
}
