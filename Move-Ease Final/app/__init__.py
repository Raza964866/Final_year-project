from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail
from config import Config

db = SQLAlchemy()
mail = Mail()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    mail.init_app(app)

    # Register Blueprints
    # Register Blueprints
    from app.auth import auth_bp
    from app.customer import customer_bp
    from app.admin import admin_bp, staff_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(customer_bp, url_prefix='/customer')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(staff_bp, url_prefix='/staff')
    
    from app.voice import bp as voice_bp
    app.register_blueprint(voice_bp, url_prefix='/voice')

    # Home route redirecting to customer home or similar
    @app.route('/')
    def index():
        return render_template('customer/index.html') # Placeholder, will be updated

    # Favicon route to prevent 404 errors
    @app.route('/favicon.ico')
    def favicon():
        return '', 204

    # Chat route for AI Agent
    @app.route('/chat', methods=['POST'])
    def chat():
        from flask import request, jsonify
        from app.agents.graph import app_graph
        from langchain_core.messages import HumanMessage
        
        try:
            data = request.get_json()
            message = data.get('message', '')
            
            if not message:
                return jsonify({'response': 'Please provide a message.'})
            
            # Process message through AI agent
            result = app_graph.invoke({
                'messages': [HumanMessage(content=message)],
                'next_step': '',
                'translated_text': ''
            })
            
            # Get the last AI message
            ai_response = result['messages'][-1].content if result['messages'] else 'I apologize, but I could not process your request.'
            
            return jsonify({'response': ai_response})
            
        except Exception as e:
            print(f"Chat error: {e}")
            return jsonify({'response': 'I can only answer questions related to our moving services and policies.'})

    # Error handlers
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template('500.html'), 500

    return app
