import ast
import json
import os
import sys
import jedi

project_root = os.path.abspath(".")  # You can change this to your project root directory

def classify_callee(module_path, function_name=None):
    if module_path is None:
        return "builtin"
    
    # Check if it's a Python built-in function
    builtin_functions = {
        'len', 'str', 'int', 'float', 'bool', 'list', 'dict', 'tuple', 'set',
        'print', 'input', 'range', 'enumerate', 'zip', 'map', 'filter',
        'abs', 'max', 'min', 'sum', 'sorted', 'reversed', 'any', 'all',
        'type', 'isinstance', 'hasattr', 'getattr', 'setattr', 'delattr',
        'open', 'iter', 'next', 'round', 'pow', 'divmod', 'hash', 'id',
        'ord', 'chr', 'bin', 'oct', 'hex', 'repr', 'eval', 'exec'
    }
    
    # Check if it's a client library method (boto3, http/grpc clients)
    client_library_methods = {
        # boto3 methods
        'list_buckets', 'put_object', 'get_object', 'delete_object',
        'list_objects', 'list_objects_v2', 'head_object', 'copy_object',
        'create_bucket', 'delete_bucket', 'get_bucket_location',
        'client', 'resource',  # boto3 core
        # HTTP/REST clients
        'get', 'post', 'put', 'delete', 'patch', 'head', 'options',
        'request', 'session',
        # gRPC clients
        'call', 'invoke', 'stream', 'stub',
        # Database clients
        'execute', 'query', 'fetch', 'connect', 'cursor',
    }
    
    # Check if it's a regular library method
    regular_library_methods = {
        'jsonify', 'render_template', 'redirect', 'url_for',  # flask
        'dumps', 'loads',  # json processing
        'encode', 'decode',  # encoding
    }
    
    if function_name and function_name in builtin_functions:
        return "builtin"
    elif module_path and ('typeshed' in module_path or 'builtins.pyi' in module_path):
        return "builtin"
    elif os.path.abspath(module_path).startswith(project_root):
        # Check if it's a known third-party library method, even if the path shows as internal
        if function_name and function_name in client_library_methods:
            return "client_library"
        elif function_name and function_name in regular_library_methods:
            return "library"
        return "internal"
    else:
        # For external paths, infer the type based on the function name
        if function_name and function_name in client_library_methods:
            return "client_library"
        return "library"

def find_python_files(directory):
    """Recursively find all Python files in the directory, excluding virtual environment directories"""
    python_files = []
    excluded_dirs = {'venv', '.venv', 'env', '.env', '__pycache__', '.git', 'node_modules'}
    
    for root, dirs, files in os.walk(directory):
        # Exclude virtual environments and other unnecessary directories
        dirs[:] = [d for d in dirs if d not in excluded_dirs]
        
        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))
    return python_files

def find_function_in_files(file_paths, function_name):
    """Find the specified function in multiple files"""
    for file_path in file_paths:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source, filename=file_path)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name == function_name:
                    return file_path, source, tree, node
        except Exception:
            continue
    return None, None, None, None

def find_callers_in_files(file_paths, function_name):
    """Find places where the specified function is called in multiple files"""
    callers = []
    
    for file_path in file_paths:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source, filename=file_path)
            
            # Create function definition mapping
            function_nodes = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    function_nodes[node.name] = node
            
            # Find function calls
            for func_name, func_node in function_nodes.items():
                for node in ast.walk(func_node):
                    if isinstance(node, ast.Call):
                        called_name = None
                        if isinstance(node.func, ast.Name):
                            called_name = node.func.id
                        elif isinstance(node.func, ast.Attribute):
                            called_name = node.func.attr
                        if called_name == function_name:
                            caller_type = "internal" if os.path.abspath(file_path).startswith(project_root) else "library"
                            callers.append({
                                "name": func_name,
                                "line": node.lineno,
                                "file": os.path.abspath(file_path),
                                "type": caller_type
                            })
        except Exception:
            continue
    
    return callers

def analyze(path, function_name):
    # Determine if the input is a file or directory
    if os.path.isfile(path):
        file_paths = [path]
        target_file = path
    elif os.path.isdir(path):
        file_paths = find_python_files(path)
        # Find function in all files
        target_file, source, tree, target_func_node = find_function_in_files(file_paths, function_name)
        if target_file is None:
            print(json.dumps({"error": f"Function '{function_name}' not found in directory {path}"}))
            return
    else:
        print(json.dumps({"error": f"Path '{path}' is neither a file nor a directory"}))
        return
    
    # If it's a single file, process it in the original way
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source, filename=path)
        
        target_func_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == function_name:
                target_func_node = node
                break
        
        if not target_func_node:
            print(json.dumps({"error": f"Function '{function_name}' not found in {path}"}))
            return

    # Use jedi to find callees
    script = jedi.Script(code=source, path=target_file)
    callees = []

    # Traverse Call nodes within the function body
    for node in ast.walk(target_func_node):
        if isinstance(node, ast.Call):
            if hasattr(node.func, "id"):  # Simple function name
                name = node.func.id
                line, col = node.lineno, node.col_offset
            elif isinstance(node.func, ast.Attribute):  # obj.method()
                name = node.func.attr
                line, col = node.lineno, node.col_offset
            else:
                continue

            # Use jedi to determine module_path
            try:
                refs = script.goto(line=line, column=col)
                if refs:
                    module_path = str(refs[0].module_path) if refs[0].module_path else None
                else:
                    module_path = None
            except Exception:
                module_path = None

            callees.append({
                "name": name,
                "line": line,
                "file": module_path if module_path else None,
                "type": classify_callee(module_path, name)
            })

    # Find callers - if in directory mode, search across files, otherwise only search within the same file
    if os.path.isdir(path):
        callers = find_callers_in_files(file_paths, function_name)
    else:
        callers = []
        # Create a mapping from function definitions to their nodes
        function_nodes = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                function_nodes[node.name] = node
        
        # Find calls in each function
        for func_name, func_node in function_nodes.items():
            for node in ast.walk(func_node):
                if isinstance(node, ast.Call):
                    called_name = None
                    if isinstance(node.func, ast.Name):
                        called_name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        called_name = node.func.attr
                    if called_name == function_name:
                        callers.append({
                            "name": func_name,
                            "line": node.lineno,
                            "file": os.path.abspath(target_file),
                            "type": "internal"
                        })

    result = {
        "language": "python",
        "file": os.path.abspath(target_file),
        "function": function_name,
        "callees": callees,
        "callers": callers
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python python_call_graph.py <file_path> <function_name>")
        sys.exit(1)

    analyze(sys.argv[1], sys.argv[2])
