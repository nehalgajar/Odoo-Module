import json
import logging

_logger = logging.getLogger(__name__)

class ResponseParser:
    def __init__(self, env):
        self.env = env

    def parse_and_store(self, analysis_record, ai_response_str):
        try:
            import re
            import json
            
            cleaned_str = ai_response_str.strip()
            if cleaned_str.startswith('```json'):
                cleaned_str = cleaned_str[7:]
            elif cleaned_str.startswith('```'):
                cleaned_str = cleaned_str[3:]
            if cleaned_str.endswith('```'):
                cleaned_str = cleaned_str[:-3]
            cleaned_str = cleaned_str.strip()
            
            data = None
            try:
                # Try strict JSON parsing first
                match = re.search(r'\{.*\}', cleaned_str, re.DOTALL)
                if match:
                    data = json.loads(match.group(0))
                else:
                    data = json.loads(cleaned_str)
            except json.JSONDecodeError:
                # If JSON is broken, we fall back to the robust Regex extractor
                pass
            
            if not data:
                # Ultimate Bulletproof Fallback: Regex Extraction
                # If the AI was cut off mid-sentence, we extract whatever it successfully printed
                data = {'top_recommendation': {}, 'priority_queue': []}
                
                # Extract all MOs manually if JSON is deeply broken
                mo_ids = re.findall(r'"mo_id":\s*(\d+)', cleaned_str)
                scores = re.findall(r'"priority_score":\s*(\d+)', cleaned_str)
                statuses = re.findall(r'"status":\s*"([^"]+)"', cleaned_str)
                reasonings = re.findall(r'"reasoning":\s*"([^"]*)', cleaned_str)
                
                if mo_ids:
                    # top_recommendation is usually the last one in the JSON
                    data['top_recommendation'] = {
                        'mo_id': int(mo_ids[-1]),
                        'priority_score': int(scores[-1]) if scores else 90,
                        'status': statuses[-1] if statuses else 'READY',
                        'reasoning': reasonings[-1] if reasonings else "Prioritized based on available data."
                    }
                    
                    for i, mid in enumerate(mo_ids):
                        data['priority_queue'].append({
                            'mo_id': int(mid),
                            'priority_score': int(scores[i]) if i < len(scores) else 80,
                            'status': statuses[i] if i < len(statuses) else 'WAITING',
                            'reasoning': reasonings[i] + "..." if i < len(reasonings) else ""
                        })
                else:
                    data['top_recommendation'] = {}
            
            rank = 1
            top_rec = data.get('top_recommendation', {})
            if top_rec and top_rec.get('mo_id'):
                mo_id = int(top_rec.get('mo_id'))
                if not self.env['mrp.production'].browse(mo_id).exists():
                    # Instead of raising an error, just log it and skip to prevent dashboard crash
                    _logger.warning(f"AI returned invalid MO ID for top recommendation: {mo_id}")
                else:
                    reasoning = top_rec.get('reasoning', '')

                    # Store Top Recommendation
                    self.env['ai.mo.priority.recommendation'].create({
                        'analysis_id': analysis_record.id,
                        'production_id': mo_id,
                        'rank': rank,
                        'priority_score': top_rec.get('priority_score', 0),
                        'confidence_score': top_rec.get('confidence_score', 0),
                        'status': top_rec.get('status', 'WAITING'),
                        'reasoning': reasoning
                    })
                    rank += 1
            
            # Process Priority Queue
            for item in data.get('priority_queue', []):
                mo_id = item.get('mo_id')
                if mo_id:
                    mo_id_int = int(mo_id)
                    mo = self.env['mrp.production'].browse(mo_id_int)
                    if mo.exists():
                        # Don't duplicate the top recommendation in the queue if it's already saved
                        existing = self.env['ai.mo.priority.recommendation'].search([
                            ('analysis_id', '=', analysis_record.id),
                            ('production_id', '=', mo_id_int)
                        ])
                        if not existing:
                            self.env['ai.mo.priority.recommendation'].create({
                                'analysis_id': analysis_record.id,
                                'production_id': mo_id_int,
                                'rank': rank,
                                'priority_score': item.get('priority_score', 0),
                                'confidence_score': item.get('confidence_score', 0),
                                'status': item.get('status', 'WAITING'),
                                'reasoning': item.get('reasoning', '')
                            })
                            rank += 1
                
            # Process Actions
            actions = data.get('suggested_actions', [])
            for action in actions:
                self.env['ai.mo.priority.action'].create({
                    'analysis_id': analysis_record.id,
                    'action_type': action.get('action_type', ''),
                    'description': action.get('description', ''),
                    'target_model': action.get('target_model', ''),
                    'target_id': action.get('target_id', 0)
                })
                
        except json.JSONDecodeError as e:
            _logger.error(f"Failed to parse AI response: {e}")
            raise ValueError("Failed to parse AI response. Expected valid JSON.")
