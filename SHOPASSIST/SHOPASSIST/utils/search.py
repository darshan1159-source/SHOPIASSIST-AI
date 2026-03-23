import json
import os

class ProductSearch:
    def __init__(self, products_file="data/products.json"):
        self.products = []
        self.load_products(products_file)
    
    def load_products(self, file_path):
        """Load products from JSON file"""
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.products = data.get('products', [])
                print(f"✅ Loaded {len(self.products)} products")
        else:
            print(f"⚠️  Warning: {file_path} not found")
            self.products = []
    
    def search(self, query="", category=None, max_price=None, limit=10):
        """Search products with filters - ENHANCED FOR 105 PRODUCTS"""
        results = self.products.copy()
        
        print(f"🔍 Search: query='{query}', category={category}, max_price={max_price}")
        
        # Filter by category (includes subcategories)
        if category:
            results = [p for p in results 
                      if category.lower() in p.get('category', '').lower() or
                         category.lower() in p.get('subcategory', '').lower() or
                         category.lower() in p.get('name', '').lower() or
                         category.lower() in p.get('description', '').lower()]
            print(f"   After category filter: {len(results)} products")
        
        # Filter by price
        if max_price:
            results = [p for p in results 
                      if p.get('price', 0) <= max_price]
            print(f"   After price filter: {len(results)} products")
        
        # Search by keywords
        if query and results:
            keywords = query.lower().split()
            scored_results = []
            
            for product in results:
                score = 0
                searchable = f"{product.get('name', '')} {product.get('description', '')} {product.get('brand', '')} {product.get('category', '')} {product.get('subcategory', '')}".lower()
                
                # Count keyword matches
                for keyword in keywords:
                    if len(keyword) > 2:
                        if keyword in searchable:
                            score += searchable.count(keyword)
                
                # Give points to all if query is too general
                if not keywords or len(keywords) <= 2:
                    score = 1
                
                product_copy = product.copy()
                product_copy['_score'] = score
                scored_results.append(product_copy)
            
            results = sorted(scored_results, key=lambda x: x.get('_score', 0), reverse=True)
            print(f"   After scoring: {len(results)} products")
        
        return results[:limit]
    
    def get_by_id(self, product_id):
        """Get product by ID"""
        for product in self.products:
            if product.get('id') == product_id:
                return product
        return None
    
    def get_categories(self):
        """Get all unique categories"""
        categories = set()
        for product in self.products:
            categories.add(product.get('category'))
        return sorted(list(categories))
