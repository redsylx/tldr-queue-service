import os
import logging
from urllib.parse import quote
from flask import Flask, request, jsonify
from google.cloud import storage
from google.cloud import tasks_v2
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)

GCS_BUCKET_NAME = os.environ.get('GCS_BUCKET_NAME')
GCP_PROJECT = os.environ.get('GCP_PROJECT')
GCP_LOCATION = os.environ.get('GCP_LOCATION')
QUEUE_NAME = os.environ.get('QUEUE_NAME')
CLOUD_TASKS_TARGET_URL = os.environ.get('CLOUD_TASKS_TARGET_URL')

storage_client = storage.Client()
tasks_client = tasks_v2.CloudTasksClient()


@app.route('/upload', methods=['POST'])
def upload_file():
    if not GCS_BUCKET_NAME:
        return jsonify({'error': 'GCS_BUCKET_NAME is not set'}), 500

    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    fileName = request.form.get('fileName')
    if not fileName:
        return jsonify({'error': 'fileName is required'}), 400

    try:
        bucket = storage_client.bucket(GCS_BUCKET_NAME)
        blob = bucket.blob(fileName)
        blob.upload_from_file(file)

        return jsonify({
            'message': 'File uploaded successfully',
            'filename': file.filename,
            'bucket': GCS_BUCKET_NAME
        }), 200
    except Exception as e:
        logging.exception('Upload failed')
        return jsonify({'error': str(e)}), 500


@app.route('/news', methods=['GET'])
def enqueue_news():
    title = request.args.get('title')
    if not title:
        return jsonify({'error': 'title query parameter is required'}), 400

    if not all([GCP_PROJECT, GCP_LOCATION, QUEUE_NAME, CLOUD_TASKS_TARGET_URL]):
        return jsonify({'error': 'Cloud Tasks configuration is incomplete'}), 500

    parent = tasks_client.queue_path(GCP_PROJECT, GCP_LOCATION, QUEUE_NAME)
    url = f'{CLOUD_TASKS_TARGET_URL}/process?text={quote(title)}'

    task = {
        'http_request': {
            'http_method': tasks_v2.HttpMethod.POST,
            'url': url,
        }
    }

    try:
        response = tasks_client.create_task(parent=parent, task=task)
        return jsonify({
            'message': 'Task enqueued successfully',
            'task_name': response.name,
            'title': title,
        }), 200
    except Exception as e:
        logging.exception('Failed to enqueue task')
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
