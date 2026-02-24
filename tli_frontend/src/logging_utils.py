
import logging as log
class CustomFormatter(log.Formatter):
    grey = "\x1b[38;21m"
    yellow = "\x1b[33;21m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    format = "%(asctime)s %(funcName)s:%(levelname)s:%(message)s"

    FORMATS = {
        log.DEBUG: grey + format + reset,
        log.INFO: grey + format + reset,
        log.WARNING: yellow + format + reset,
        log.ERROR: bold_red + format + reset,
        log.CRITICAL: bold_red + format + reset
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = log.Formatter(log_fmt)
        return formatter.format(record)



def configure_logger(level,scriptname:str,username:str):
    # Define the log format with timestamp and function name
    log_format = "%(asctime)s %(funcName)s:%(levelname)s:%(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logger = log.getLogger()
    logger.setLevel(level)

    console_handler = log.StreamHandler()
    # file_handler = log.FileHandler(f"/tmp/{username}_tli_toplevel_{datetime.now().timestamp()}.log")
    file_handler = log.FileHandler(f"/tmp/{username}_{scriptname}.log")

    basic_formatter = log.Formatter(fmt=log_format, datefmt=date_format)
    color_formatter = CustomFormatter()
    
    file_handler.setFormatter(basic_formatter)
    console_handler.setFormatter(color_formatter)

    # Add handlers to the logger
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)



import os

def format_error_context(file_path: str, error_index: int, context_lines: int = 2) -> str:
    """
    Return a Rust-style error context snippet for logging.

    :param file_path: Path to the file being parsed
    :param error_index: Character index of the error (0-based)
    :param context_lines: Number of lines before and after the error to include
    :return: Formatted string
    """
    if not os.path.exists(file_path):
        return f"Error: file '{file_path}' not found."

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        data = f.read()

    if error_index < 0 or error_index >= len(data):
        return f"Error: index {error_index} out of range (file length {len(data)})"

    # Find line/column of error
    line = data.count("\n", 0, error_index) + 1
    col = error_index - data.rfind("\n", 0, error_index)
    if col == error_index + 1:  # no newline found before
        col = error_index + 1

    # Get lines
    lines = data.splitlines()
    error_line_idx = line - 1

    start = max(0, error_line_idx - context_lines)
    end = min(len(lines), error_line_idx + context_lines + 1)

    # Build snippet
    snippet = [f"--> {file_path}:{line}:{col}"]
    for i in range(start, end):
        prefix = f"{i+1:4} | "
        snippet.append(prefix + lines[i])
        if i == error_line_idx:
            marker = " " * (col - 1) + "^"
            snippet.append("     | " + marker)

    return "\n".join(snippet)

