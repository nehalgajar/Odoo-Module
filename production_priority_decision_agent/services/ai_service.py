import logging
import json

_logger = logging.getLogger(__name__)

class AiService:
    def __init__(self, env):
        self.env = env

    def call_ai(self, prompt):
        provider = self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.provider', 'openai')
        api_key = self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.api_key', '')

        if not api_key:
            raise ValueError("AI API Key is not configured. Please configure it in settings.")

        model_name = self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.model', '')
        temperature = float(self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.temperature', 0.2))
        max_tokens = int(self.env['ir.config_parameter'].sudo().get_param('ai.mo.priority.max_tokens', 8192))
        max_tokens = max(max_tokens, 8192) # Guarantee minimum to prevent JSON cutoff
        
        import urllib.request
        import urllib.error
        import json
        import time
        
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                if provider == 'gemini':
                    if not model_name: model_name = 'gemini-2.5-flash'
                    
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name.strip()}:generateContent?key={api_key}"
                    payload = {
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {
                            "temperature": temperature,
                            "maxOutputTokens": max_tokens,
                        }
                    }
                    headers = {'Content-Type': 'application/json'}
                    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers)
                    
                    with urllib.request.urlopen(req) as response:
                        response_data = json.loads(response.read().decode('utf-8'))
                        text_output = response_data['candidates'][0]['content']['parts'][0]['text']
                        with open('/tmp/ai_response.txt', 'w') as f:
                            f.write(json.dumps(response_data, indent=2))
                        return text_output
                        
                elif provider == 'openai':
                    if not model_name: model_name = 'gpt-4o'
                    url = "https://api.openai.com/v1/chat/completions"
                    payload = {
                        "model": model_name,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": temperature,
                        "max_tokens": max_tokens
                    }
                    headers = {
                        'Content-Type': 'application/json',
                        'Authorization': f'Bearer {api_key}'
                    }
                    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers)
                    
                    with urllib.request.urlopen(req) as response:
                        response_data = json.loads(response.read().decode('utf-8'))
                        return response_data['choices'][0]['message']['content']
                        
                elif provider == 'anthropic':
                    if not model_name: model_name = 'claude-3-5-sonnet-20240620'
                    url = "https://api.anthropic.com/v1/messages"
                    payload = {
                        "model": model_name,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": temperature,
                        "max_tokens": max_tokens
                    }
                    headers = {
                        'Content-Type': 'application/json',
                        'x-api-key': api_key,
                        'anthropic-version': '2023-06-01'
                    }
                    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers)
                    
                    with urllib.request.urlopen(req) as response:
                        response_data = json.loads(response.read().decode('utf-8'))
                        return response_data['content'][0]['text']
                        
                else:
                    raise ValueError(f"Provider {provider} is not recognized. Please choose openai, anthropic, or gemini.")
                    
            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8')
                if e.code == 503 and attempt < max_retries - 1:
                    _logger.warning(f"AI API 503 High Demand Error. Retrying in {retry_delay}s... (Attempt {attempt + 1}/{max_retries})")
                    time.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                raise ValueError(f"API HTTP Error {e.code}: {e.reason} - {error_body}")
            except urllib.error.URLError as e:
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2
                    continue
                raise ValueError(f"Failed to connect to AI API: {str(e.reason)}")
            except Exception as e:
                raise ValueError(f"Error calling AI API: {str(e)}")
