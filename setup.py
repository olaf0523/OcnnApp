import sys
from cx_Freeze import setup, Executable

# Dependencies
build_exe_options = {
    "packages": [
        "tkinter",
        "requests",
        "bs4",
        "PIL",
        "openpyxl",
        "queue",
        "threading",
        "json",
        "datetime",
        "os",
        "io"
    ],
    "include_files": [
        # Add any additional files your app needs, like:
        "個別出品ツール.xlsx"  # Make sure this file exists in your project directory
    ],
    "excludes": ["test", "unittest"],
}

# Base for GUI applications
base = None
if sys.platform == "win32":
    base = "Win32GUI"

setup(
    name="YahooScraperTool",
    version="1.0",
    description="Yahoo Product Scraper Tool",
    options={"build_exe": build_exe_options},
    executables=[
        Executable(
            "yahoo_scraper.py",  # Your main script filename
            base=base,
            icon=None,  # Add icon path if you have one
            target_name="YahooScraperTool"
        )
    ]
)