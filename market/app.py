import os
from __init__ import app
from scheduler import start_scheduler

if __name__ == "__main__":

    #  Start scheduler only in Flask's active debug process
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_scheduler()
        
    app.run(debug=True)