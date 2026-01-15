from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="metasanitize",
    version="0.1.0",
    author="Security Engineering Team",
    description="Privacy-focused metadata extraction and sanitization tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Security",
        "Topic :: Multimedia",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.11",
    install_requires=[
        "Pillow>=10.0.0",
        "piexif>=1.1.3",
        "PyPDF2>=3.0.0",
        "pikepdf>=8.0.0",
        "python-docx>=1.0.0",
        "mutagen>=1.47.0",
        "pymediainfo>=6.0.0",
        "pydantic>=2.0.0",
        "pyyaml>=6.0.0",
        "click>=8.1.0",
        "rich>=13.0.0",
        "tabulate>=0.9.0",
        "python-dateutil>=2.8.0",
        "pytz>=2023.3",
        "faker>=20.0.0",
    ],
    entry_points={
        "console_scripts": [
            "metasanitize=metasanitize.cli.main:cli",
        ],
    },
)
