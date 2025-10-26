from flask import Flask, request, jsonify, render_template
import requests
import json
import re
import os

app = Flask(__name__)

# LLaMA API configuration
LLAMA_API_URL = "http://localhost:11434/api/generate"

def call_llama_model(prompt):
    """Call LLaMA model and return response"""
    payload = {
        "model": "llama2",
        "prompt": prompt,
        "stream": False
    }
    
    try:
        response = requests.post(LLAMA_API_URL, json=payload, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"error": str(e)}

def extract_json_from_text(text):
    """Extract JSON from LLaMA response"""
    try:
        json_match = re.search(r'\{[^{}]*\{[^{}]*\}[^{}]*\}|\{[^{}]*\}', text, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            parsed_json = json.loads(json_str)
            return {"success": True, "json": parsed_json}
        else:
            return {"success": False, "error": "No JSON found in response"}
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"Invalid JSON: {str(e)}"}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/convert', methods=['POST'])
def convert_to_json():
    data = request.get_json()
    
    if not data or 'text' not in data:
        return jsonify({"error": "Missing 'text' in request body"}), 400
    
    text = data['text']
    
    prompt = f'Convert this text to JSON: "{text}". Return ONLY valid JSON without explanations.'
    
    llama_response = call_llama_model(prompt)
    
    if "error" in llama_response:
        return jsonify({"error": llama_response["error"]}), 500
    
    extraction_result = extract_json_from_text(llama_response.get("response", ""))
    
    if extraction_result["success"]:
        return jsonify({
            "success": True,
            "input_text": text,
            "json_output": extraction_result["json"]
        })
    else:
        return jsonify({
            "success": False,
            "input_text": text,
            "error": extraction_result["error"]
        })

@app.route('/api/health')
def health_check():
    try:
        response = requests.get("http://localhost:11434/api/tags")
        return jsonify({
            "status": "healthy",
            "llama_connection": "connected"
        })
    except:
        return jsonify({
            "status": "healthy",
            "llama_connection": "disconnected"
        })

if __name__ == '__main__':
    app.run(debug=True, port=5000)