import os
import logging
from flask import Flask, request, jsonify
from google.cloud import storage
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)

GCS_BUCKET_NAME = os.environ.get('GCS_BUCKET_NAME')
storage_client = storage.Client()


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


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
