pipeline {
    agent any
    triggers { githubPush() }
    stages {
        stage('Code Fetch') {
            steps {
                script {
                    def scmVars = checkout scm
                    echo "Repository: ${scmVars.GIT_URL}"
                    echo "Branch: ${scmVars.GIT_BRANCH}"
                    echo "Commit: ${scmVars.GIT_COMMIT}"
                }
                sh 'git status && git log -1 --oneline'
            }
        }
    }
}
