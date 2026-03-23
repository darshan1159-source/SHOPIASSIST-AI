import requests
import json
import re

class OllamaClient:
    def __init__(self, model="llama3.2:3b"):
        self.model = model
        self.base_url = "http://localhost:11434"
    
    def chat(self, prompt, system_prompt="You are a helpful shopping assistant."):
        """Send a chat request to Ollama"""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "system": system_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 200
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()["response"].strip()
            else:
                return "Sorry, I couldn't process that. Try again."
                
        except Exception as e:
            print(f"Ollama Error: {e}")
            return "Connection error. Is Ollama running?"
    
    def extract_intent(self, user_message):
        """Extract shopping intent - ENHANCED FOR ALL CATEGORIES"""
        message_lower = user_message.lower()
        
        intent = {
            "category": None,
            "max_price": None,
            "keywords": []
        }
        
        # Enhanced category detection
        category_map = {
            'smartphones': ['phone', 'mobile', 'smartphone', 'android', 'iphone', '5g'],
            'laptops': ['laptop', 'notebook', 'computer', 'macbook', 'gaming laptop'],
            'shoes': ['shoe', 'sneaker', 'footwear', 'boots', 'sandals', 'slippers', 'heels', 'running shoes'],
            'clothing': ['shirt', 't-shirt', 'jeans', 'dress', 'kurti', 'suit', 'blazer', 'trouser', 
                        'clothes', 'wear', 'hoodie', 'saree', 'kurta', 'palazzo'],
            'appliances': ['refrigerator', 'fridge', 'washing machine', 'ac', 'air conditioner', 
                          'microwave', 'appliance', 'cooler', 'purifier', 'vacuum', 'geyser']
        }
        
        for category, keywords in category_map.items():
            if any(keyword in message_lower for keyword in keywords):
                intent['category'] = category
                break
        
        # Extract price
        price_patterns = [
            r'under\s*(\d+)',
            r'below\s*(\d+)',
            r'less\s*than\s*(\d+)',
            r'within\s*(\d+)',
            r'budget\s*(\d+)',
            r'₹\s*(\d+)',
            r'rs\.?\s*(\d+)'
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, message_lower)
            if match:
                intent['max_price'] = int(match.group(1))
                break
        
        # Extract keywords
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
                     'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'me', 
                     'show', 'find', 'get', 'need', 'want', 'looking', 'under', 'below'}
        
        words = re.findall(r'\b\w+\b', message_lower)
        intent['keywords'] = [w for w in words if w not in stop_words and len(w) > 2]
        
        return intent
