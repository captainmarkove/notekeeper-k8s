// Builds the NoteKeeper image and pushes it to DockerHub (b0g3y/notes-app).
pipeline {
    agent any
    environment {
        IMAGE = 'b0g3y/notes-app'
    }
    stages {
        stage('Checkout') {
            steps { checkout scm }
        }
        stage('Build and push image') {
            steps {
                script {
                    docker.withRegistry('https://index.docker.io/v1/', 'dockerhub-credentials') {
                        def img = docker.build("${IMAGE}:1.0", 'app')
                        img.push()
                        img.push('latest')
                    }
                }
                sh 'docker images b0g3y/notes-app'
            }
        }
    }
}
