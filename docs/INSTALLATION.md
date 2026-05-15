# Installation

## Windows quick start

1. Install Python 3.10 or newer.
2. Unzip the package.
3. Open Command Prompt in the package folder.
4. Run:

```bat
python -m pip install -r requirements.txt
RUN_ME.bat
```

## Developer setup

```bat
python -m pip install -r requirements.txt -r requirements-dev.txt
set PYTHONPATH=%CD%\src
pytest
```
