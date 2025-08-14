from flask import Flask, render_template, jsonify
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from opentelemetry import trace
import os
import inspect

# Initialize tracer
tracer = trace.get_tracer(__name__)

def add_code_location_attributes():
    span = trace.get_current_span()
    if span:
        # Get caller information from the stack
        frame = inspect.currentframe()
        if frame and frame.f_back:
            caller_frame = frame.f_back
            file_name = os.path.basename(caller_frame.f_code.co_filename)
            line_number = caller_frame.f_lineno
            function_name = f"{caller_frame.f_code.co_name}"

            span.set_attribute("code.file.path", file_name)
            span.set_attribute("code.line.number", line_number)
            span.set_attribute("code.function.name", function_name)

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html', title='Flask Demo App')

@app.route('/about')
def about():
    return render_template('about.html', title='About - Flask Demo App')

@app.route('/api/hello')
def api_hello():
    add_code_location_attributes()
    return {'message': 'Hello from Flask API!', 'status': 'success'}

@app.route('/api/bar')
def api_bar():
    add_code_location_attributes()
    return bar()

def foo():
    """
    Method that calls AWS S3 list buckets
    """
    try:
        # Create S3 client
        s3_client = boto3.client('s3')
        
        # List buckets
        response = s3_client.list_buckets()
        
        # Extract bucket names
        buckets = [bucket['Name'] for bucket in response['Buckets']]
        
        return {
            'status': 'success',
            'buckets': buckets,
            'count': len(buckets)
        }
    except NoCredentialsError:
        return {
            'status': 'error',
            'message': 'AWS credentials not found. Please configure your AWS credentials.'
        }
    except ClientError as e:
        return {
            'status': 'error',
            'message': f'AWS ClientError: {str(e)}'
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': f'Unexpected error: {str(e)}'
        }

@tracer.start_as_current_span(
    name="process_data",
    kind=trace.SpanKind.SERVER,
    attributes={"component": "data_processor"}
)
def bar():
    """
    Method that calls foo method
    """
    result = foo()
    return jsonify({
        'message': 'Bar method called foo method',
        'foo_result': result
    })



if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
