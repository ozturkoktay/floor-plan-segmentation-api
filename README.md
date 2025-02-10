# Image Segmentation Backend Service API

## Overview

This repository contains a Flask-based API for managing PDF files, analyzing architectural floor plans that drawn in AutoCAD, and interacting with various AI models. The API provides endpoints for uploading, retrieving, and deleting PDFs, as well as performing various analyses on the content of the PDFs.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Endpoints](#api-endpoints)
- [Services](#services)
- [Models](#models)
- [Helpers](#helpers)
- [License](#license)

## Features

- Upload, retrieve, and delete PDF files.
- Analyze architectural floor plans using AI models.
- Extract and map descriptions from floor plan legends.
- Summarize floor plan pages.
- Handle user feedback and contact requests.
- Integrate with Firebase for data storage and authentication.
- Use OpenAI for natural language processing tasks.


## Installation

1. Clone the repository:
    ```sh
    git clone https://github.com/your-repo/pdf-service-api.git
    cd pdf-service-api
    ```

2. Create and activate a virtual environment:
    ```sh
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    ```

3. Install the dependencies:
    ```sh
    pip install -r requirements.txt
    ```

4. Set up environment variables:
    - Create a [.env](http://_vscodecontentref_/25) file in the root directory.
    - Add the necessary environment variables (refer to [config.py](http://_vscodecontentref_/26) for required variables).

5. Run the application:
    ```sh
    python app.py
    ```

## Configuration

Configuration settings are managed in [config.py](http://_vscodecontentref_/27). You can set environment variables in the [.env](http://_vscodecontentref_/28) file to override default settings.

## Usage

The API can be accessed at `http://localhost:5000`. You can use tools like Postman or cURL to interact with the endpoints.

## API Endpoints

### PDFs

- `GET /pdfs`: Retrieve all PDFs.
- `GET /pdfs/{pdf_id}`: Retrieve a specific PDF by ID.
- `GET /pdfs/base64/{pdf_id}`: Retrieve a PDF's Base64-encoded content.
- `POST /pdfs`: Upload a new PDF.
- `DELETE /pdfs/{pdf_id}`: Delete a specific PDF by ID.
- `PUT /pdfs/update`: Update an existing PDF's data.

### Analyze

- `POST /analyze-legend-roboflow`: Analyze the legend using the legend reading model.
- `POST /analyze-floor-plans-roboflow`: Analyze floor plans using the Roboflow model.
- `POST /decide-and-process-pdf_images`: Decide and process PDF images.
- `POST /analyze-electrical-plans-roboflow`: Analyze electrical plans using the icon reading model.
- `POST /segment-rooms-roboflow`: Analyze room plans using the Roboflow model.
- `POST /segment-rooms-unet`: Analyze room plans using the UNet model.
- `POST /analyze-floor-plans`: Analyze floor plans using the chat service.

### Feedback

- `POST /contact-us`: Save user feedback.

### LLM

- `POST /analyzellm`: Analyze floor plans using the LLM service.

### Products

- `GET /products`: Retrieve all products.
- `GET /products/{product_id}`: Retrieve a product by ID.
- `POST /products`: Create a new product.
- `DELETE /products/{product_id}`: Delete a product by ID.
- `PUT /products/update`: Update an existing product.
- `POST /products/update-prices`: Update product prices by fetching from the external API.
- `GET /products/list/{object_key}`: List products filtered by their object key.

## Services

- [ai_service.py](http://_vscodecontentref_/29): Handles AI-based image processing and analysis.
- [chat_service.py](http://_vscodecontentref_/30): Manages interactions with OpenAI for analyzing floor plans.
- [contact_service.py](http://_vscodecontentref_/31): Handles user feedback and contact requests.
- [email_service.py](http://_vscodecontentref_/32): Sends email notifications.
- [llm_service.py](http://_vscodecontentref_/33): Manages interactions with the LLM for various tasks.
- [objectDetection.py](http://_vscodecontentref_/34): Handles object detection using YOLO models.
- [pdf_service.py](http://_vscodecontentref_/35): Manages PDF-related operations.
- [segment_service.py](http://_vscodecontentref_/36): Handles room segmentation using AI models.
- [product_service.py](http://_vscodecontentref_/37): Manages product-related operations.

## Models

- [firebase_models.py](http://_vscodecontentref_/38): Defines models for interacting with Firebase Firestore.

## Helpers

- [image_preprocess.py](http://_vscodecontentref_/39): Contains functions for preprocessing images.
- [llm_client.py](http://_vscodecontentref_/40): Manages interactions with the OpenAI API using Jinja2 templates.

## License

This project is licensed under the MIT License. See the LICENSE file for more details.
