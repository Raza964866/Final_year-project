import os
import sys

# Suppress TensorFlow/Keras generic warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3' 
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

from app import create_app
from app.rag.retrieve import init_rag_system

app = create_app()

print("----------------------------------------------------------------")
print("  STARTING MOVE-EASE AGENT SYSTEM")
print("  Please wait while we load the AI Models (This may take 30-60s)...")
print("----------------------------------------------------------------")

# Preload RAG to prevent first-request timeout
# Wrap in try-except to not block startup if model fails (though RAG wont work)
try:
    init_rag_system()
except KeyboardInterrupt:
    print("\nStartup interrupted by user.")
    sys.exit(0)
except Exception as e:
    print(f"Error during model loading: {e}")

if __name__ == '__main__':
    app.run(debug=True, port=5000)
