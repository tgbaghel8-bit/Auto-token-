import re
from typing import Optional, Tuple

def parse_sms_message(text: str) -> Optional[Tuple[str, str]]:
    """
    Attempt to extract (to_number, message_body) from a text message.
    Returns None if no format matches.
    Supports all 7 required formats.
    """
    # Normalize lines: strip whitespace and keep non-empty
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None

    # Format 7: 📱 Intercepted Outgoing SMS ...
    if any("📱 Intercepted Outgoing SMS" in line for line in lines):
        to_number = None
        body_lines = []
        mode = None  # 'to' or 'body'
        for line in lines:
            if "To (Tap to copy):" in line:
                mode = 'to'
                continue
            if "Body (Tap to copy):" in line:
                mode = 'body'
                continue
            if mode == 'to' and to_number is None:
                to_number = line.strip()
                continue
            if mode == 'body':
                body_lines.append(line)
        if to_number and body_lines:
            return to_number, "\n".join(body_lines)
        return None

    # Format 1: 🏷️ MESSAGE: ... / 🏷️ RECIPIENT: ...
    if any("🏷️" in line for line in lines):
        message = None
        recipient = None
        for line in lines:
            if line.startswith("🏷️ MESSAGE:"):
                message = line.split(":", 1)[1].strip()
            elif line.startswith("🏷️ RECIPIENT:"):
                recipient = line.split(":", 1)[1].strip()
        if message and recipient:
            return recipient, message

    # Format 2: 📱 To: ... / 💬 Full Message: ...
    if any("📱 To:" in line for line in lines):
        to_number = None
        message_lines = []
        capture_message = False
        for line in lines:
            if "📱 To:" in line:
                parts = line.split("📱 To:", 1)
                if parts[1].strip():
                    to_number = parts[1].strip()
                capture_message = False
            elif "💬 Full Message:" in line:
                capture_message = True
                # Check if there's text after the label on the same line
                after = line.split("💬 Full Message:", 1)[1].strip()
                if after:
                    message_lines.append(after)
            elif capture_message:
                message_lines.append(line)
        if to_number and message_lines:
            return to_number, "\n".join(message_lines)

    # Format 3: 📍 To: ... / 💬 Message: ...
    if any("📍 To:" in line for line in lines):
        to_number = None
        message_lines = []
        capture_message = False
        for line in lines:
            if "📍 To:" in line:
                after = line.split("📍 To:", 1)[1].strip()
                if after:
                    to_number = after
                capture_message = False
            elif "💬 Message:" in line:
                capture_message = True
                after = line.split("💬 Message:", 1)[1].strip()
                if after:
                    message_lines.append(after)
            elif capture_message:
                # If a number appears right after To: label on next line
                if to_number is None and re.match(r'^\+?\d+$', line):
                    to_number = line
                else:
                    message_lines.append(line)
        if to_number and message_lines:
            return to_number, "\n".join(message_lines)

    # Format 4: To: ... / Message: ... (both inline or multiline)
    # We'll use a more flexible approach: look for lines that start with "To:" or "Message:"
    to_number = None
    message = None
    for i, line in enumerate(lines):
        if re.match(r'^To:\s*', line, re.IGNORECASE):
            after = re.sub(r'^To:\s*', '', line, flags=re.IGNORECASE).strip()
            if after:
                to_number = after
            elif i + 1 < len(lines):
                to_number = lines[i+1].strip()
        if re.match(r'^Message:\s*', line, re.IGNORECASE):
            after = re.sub(r'^Message:\s*', '', line, flags=re.IGNORECASE).strip()
            if after:
                message = after
            elif i + 1 < len(lines):
                message = lines[i+1].strip()
    if to_number and message:
        return to_number, message

    # Format 5: 📱 Receiver ... / 🔑 Message ...
    to_number = None
    message_lines = []
    mode = None
    for line in lines:
        if "📱 Receiver" in line:
            mode = 'to'
            continue
        if "🔑 Message" in line:
            mode = 'message'
            continue
        if mode == 'to' and to_number is None:
            to_number = line
        elif mode == 'message':
            message_lines.append(line)
    if to_number and message_lines:
        return to_number, "\n".join(message_lines)

    # Format 6: 📞 To: ... / 💬 Message: ...
    if any("📞 To:" in line for line in lines):
        to_number = None
        message = None
        for line in lines:
            if "📞 To:" in line:
                after = line.split("📞 To:", 1)[1].strip()
                if after:
                    to_number = after
            elif "💬 Message:" in line:
                after = line.split("💬 Message:", 1)[1].strip()
                if after:
                    message = after
        if to_number and message:
            return to_number, message

    return None