properties(
    [
        githubProjectProperty(
            displayName: 'ha-marketplace-integration-blikvm',
            projectUrlStr: 'https://github.com/ruepp-jenkins/ha-marketplace-integration-blikvm'
        ),
        disableConcurrentBuilds()
    ]
)

pipeline {
    agent {
        label 'docker'
    }

    environment {
        IMAGE = "ruepp-blikvm-ci:${env.BUILD_NUMBER}"
    }

    stages {
        stage('Check') {
            steps {
                checkout scm
                // All images are public. An empty Docker config keeps stale registry logins
                // of the agent out: ghcr.io rejects those even for public images.
                sh '''
                    export DOCKER_CONFIG="$(mktemp -d)"
                    trap 'rm -rf "$DOCKER_CONFIG"' EXIT
                    docker build --pull --target release -t "$IMAGE" .
                '''
            }
        }
        stage('Release') {
            // Never for pull requests: they must not reach the token.
            when {
                allOf {
                    branch 'master'
                    not { changeRequest() }
                }
            }
            steps {
                withCredentials([string(credentialsId: 'GITHUB_RELEASE_TOKEN', variable: 'GITHUB_TOKEN')]) {
                    sh 'docker run --rm -e GITHUB_TOKEN -e GIT_COMMIT "$IMAGE"'
                }
            }
        }
    }

    post {
        always {
            sh 'docker image rm "$IMAGE" || true'
            discordSend result: currentBuild.currentResult,
                description: env.GIT_URL,
                link: env.BUILD_URL,
                title: JOB_NAME,
                webhookURL: DISCORD_WEBHOOK
            cleanWs()
        }
    }
}
