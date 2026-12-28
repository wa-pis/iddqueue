import sys

# The patched FastAPI and Starlette releases require Python 3.11.
if sys.version_info < (3, 11):
    collect_ignore = ["unit/test_fastapi_example.py", "func/test_fastapi_example.py"]
