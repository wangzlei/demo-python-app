# Flask Demo App

This is a simple web application demonstration project built using the Python Flask framework.

## Features

- ✅ Basic Flask web application architecture
- ✅ Responsive Bootstrap UI interface
- ✅ Jinja2 template engine
- ✅ RESTful API endpoints
- ✅ Modern web development practices

## Project Structure

```
demo-python-app/
├── app.py              # Main application file
├── templates/          # HTML templates directory
│   ├── base.html       # Base template
│   ├── index.html      # Home page template
│   └── about.html      # About page template
├── requirements.txt    # Dependencies list
└── README.md          # Project documentation
```

## Installation and Running

### Method 1: Install dependencies using pip

1. Install Flask:
```bash
pip install flask
```

2. Run the application:
```bash
python app.py
```

### Method 2: Using requirements.txt

1. Install all dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python app.py
```

### Accessing the Application

After the application starts, visit in your browser:
- Home page: http://localhost:5000
- About page: http://localhost:5000/about
- API endpoint: http://localhost:5000/api/hello

## API Endpoints

- `GET /` - Home page
- `GET /about` - About page
- `GET /api/hello` - JSON API endpoint that returns welcome message

## Technology Stack

### Backend
- Python 3.x
- Flask 2.3.3
- Jinja2 Template Engine

### Frontend
- HTML5
- CSS3
- Bootstrap 5
- JavaScript (Fetch API)

## Development Notes

This project is suitable for Flask beginners to learn basic concepts, including:
- Routing and view functions
- Template rendering
- Static file handling
- API endpoint creation
- Frontend-backend interaction

## License

MIT License
