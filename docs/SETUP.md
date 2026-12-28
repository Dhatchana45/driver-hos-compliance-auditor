# Development Setup Guide

## 1. Prerequisites

Install the following:

- Python 3.12 or a compatible supported version.
- Docker Desktop.
- Git.
- PowerShell.
- PostgreSQL through Docker Compose.

## 2. Project Location

The development project is located at:

`D:\Driver Hours of Service`

## 3. Python Environment

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt