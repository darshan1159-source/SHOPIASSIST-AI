from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from utils.ollama_client import OllamaClient
from utils.search import ProductSearch

app = Flask(__name__)
CORS(app)

# Initialize components
ollama = OllamaClient(model="llama3.2:3b")
search_engine = ProductSearch()

# Store conversation context
conversations = {}

@app.route('/')
def home():
    """Main page"""
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """Main chat endpoint - SINGLE PRODUCT RECOMMENDATION"""
    data = request.json
    user_message = data.get('message', '')
    conversation_id = data.get('conversation_id', 'default')
    
    if not user_message:
        return jsonify({'error': 'No message provided'}), 400
    
    print(f"\n💬 User: {user_message}")
    
    # Initialize conversation history if not exists
    if conversation_id not in conversations:
        conversations[conversation_id] = {
            'history': [],
            'context': {}
        }
    
    # Add user message to history
    conversations[conversation_id]['history'].append({
        'role': 'user',
        'message': user_message
    })
    
    # Extract intent
    intent = ollama.extract_intent(user_message)
    print(f"🎯 Intent: {intent}")
    
    # Update context with new intent
    context = conversations[conversation_id]['context']
    if intent.get('category'):
        context['category'] = intent['category']
    if intent.get('max_price'):
        context['max_price'] = intent['max_price']
    if intent.get('keywords'):
        context['keywords'] = context.get('keywords', []) + intent['keywords']
    
    # Search products with accumulated context
    products = search_engine.search(
        query=user_message,
        category=context.get('category'),
        max_price=context.get('max_price'),
        limit=20  # Get more to analyze
    )
    
    print(f"📦 Found: {len(products)} products")
    
    # Decision logic: Single product or ask clarification
    if len(products) == 0:
        # No products found
        ai_response = generate_no_results_response(user_message, context)
        return jsonify({
            'message': ai_response,
            'products': [],
            'needs_clarification': True
        })
    
    elif len(products) == 1:
        # Perfect! Exactly one product
        ai_response = generate_single_recommendation(products[0], user_message)
        return jsonify({
            'message': ai_response,
            'products': [products[0]],
            'needs_clarification': False
        })
    
    else:
        # Multiple products - need to narrow down
        # Try to intelligently pick one if query is specific enough
        best_match = find_best_match(products, user_message, intent)
        
        if best_match and is_specific_query(user_message, intent):
            # Query is specific enough, recommend the best match
            ai_response = generate_single_recommendation(best_match, user_message)
            return jsonify({
                'message': ai_response,
                'products': [best_match],
                'needs_clarification': False
            })
        else:
            # Ask clarifying question
            ai_response = generate_clarification_question(products, context, user_message)
            return jsonify({
                'message': ai_response,
                'products': [],  # Don't show products yet
                'needs_clarification': True,
                'options_count': len(products)
            })

def find_best_match(products, query, intent):
    """Find the single best matching product"""
    # If products already have scores, use the top one
    if products and '_score' in products[0]:
        return products[0]
    
    # Otherwise, score based on query keywords
    query_lower = query.lower()
    best_product = None
    best_score = 0
    
    for product in products:
        score = 0
        searchable = f"{product.get('name', '')} {product.get('description', '')} {product.get('brand', '')}".lower()
        
        # Exact brand match gets high score
        if intent.get('keywords'):
            for keyword in intent['keywords']:
                if keyword in product.get('brand', '').lower():
                    score += 10
                if keyword in product.get('name', '').lower():
                    score += 5
        
        # Count keyword matches
        for word in query_lower.split():
            if len(word) > 3 and word in searchable:
                score += 1
        
        # Prefer higher-rated products as tiebreaker
        score += product.get('rating', 0) * 0.1
        
        if score > best_score:
            best_score = score
            best_product = product
    
    return best_product

def is_specific_query(query, intent):
    """Check if query is specific enough to recommend without asking"""
    query_lower = query.lower()
    
    # If brand is mentioned, it's specific
    brands = ['apple', 'samsung', 'nike', 'adidas', 'lg', 'sony', 'oneplus', 'xiaomi', 
              'dell', 'hp', 'asus', 'lenovo', 'puma', 'bata', 'levis']
    
    if any(brand in query_lower for brand in brands):
        return True
    
    # If multiple specific keywords
    if intent.get('keywords') and len(intent['keywords']) >= 3:
        return True
    
    # If exact model or specific features mentioned
    specific_terms = ['pro', 'ultra', 'max', 'air', 'gaming', 'flagship', 'budget']
    if any(term in query_lower for term in specific_terms):
        return True
    
    return False

def generate_single_recommendation(product, query):
    """Generate AI response recommending single product"""
    prompt = f"""User is looking for: "{query}"

Perfect match found:
Product: {product['name']}
Brand: {product['brand']}
Price: ₹{product['price']:,}
Rating: {product['rating']}/5
Description: {product['description']}

Write a confident, enthusiastic recommendation (2-3 sentences) explaining why this is perfect for them. Be conversational and helpful."""
    
    try:
        response = ollama.chat(prompt, "You are a helpful shopping assistant who recommends products confidently.")
        return response
    except:
        return f"Great choice! I recommend the **{product['name']}** by {product['brand']}. It's priced at ₹{product['price']:,} and has a {product['rating']}/5 rating. {product['description'][:100]}..."

def generate_clarification_question(products, context, query):
    """Generate AI question to narrow down options"""
    # Analyze what we need to ask about
    brands = list(set([p.get('brand') for p in products[:10]]))
    price_range = {
        'min': min([p.get('price', 0) for p in products]),
        'max': max([p.get('price', 0) for p in products])
    }
    
    # Determine what to ask about
    if len(brands) > 3 and not context.get('brand'):
        # Ask about brand preference
        top_brands = brands[:4]
        prompt = f"""User is looking for: "{query}"

I found {len(products)} options from multiple brands including {', '.join(top_brands)}.

Ask a friendly question about which brand they prefer or if they have a budget in mind. Be conversational and helpful (1-2 sentences)."""
    
    elif price_range['max'] - price_range['min'] > 20000 and not context.get('max_price'):
        # Ask about budget
        prompt = f"""User is looking for: "{query}"

I found {len(products)} options with prices ranging from ₹{price_range['min']:,} to ₹{price_range['max']:,}.

Ask a friendly question about their budget range. Be conversational (1-2 sentences)."""
    
    else:
        # Ask about specific features/use case
        prompt = f"""User is looking for: "{query}"

I found {len(products)} great options that could work.

Ask a friendly question about their main use case or specific features they need (like camera quality, gaming performance, battery life, etc.). Be conversational (1-2 sentences)."""
    
    try:
        response = ollama.chat(prompt, "You are a helpful shopping assistant asking clarifying questions.")
        return response
    except:
        return f"I found {len(products)} options that could work for you. Could you tell me more about your budget or any specific features you're looking for? This will help me find the perfect match!"

def generate_no_results_response(query, context):
    """Generate response when no products found"""
    prompt = f"""User searched for: "{query}"

No products found matching this query.

Context: {context}

Write a helpful response (2 sentences) suggesting:
1. They try different keywords
2. Or increase their budget if they specified one
3. Or ask about what they're specifically looking for

Be friendly and encouraging."""
    
    try:
        response = ollama.chat(prompt, "You are a helpful shopping assistant.")
        return response
    except:
        return "I couldn't find any products matching that exact criteria. Could you try different keywords or let me know more about what you're looking for? I'm here to help!"

@app.route('/api/products/search', methods=['GET'])
def search_products():
    """Direct product search"""
    query = request.args.get('q', '')
    category = request.args.get('category')
    max_price = request.args.get('max_price', type=int)
    
    products = search_engine.search(query, category, max_price)
    
    return jsonify({
        'products': products,
        'count': len(products)
    })

if __name__ == '__main__':
    print("🚀 Starting AI Shopping Assistant...")
    print("📱 Open: http://localhost:5000")
    print("🤖 Using model: llama3.2:3b")
    print(f"📊 Loaded {len(search_engine.products)} products")
    print("🎯 Mode: Single Product Recommendation with Clarifying Questions\n")
    app.run(debug=True, port=5000)
