# pip install requests pydub
# 5, 45 might be the best voices for vietnamese
import datetime
import os
import json
from requests import Session
from pydub import AudioSegment

# CONFIGURATION VARIABLES (adjustable)
INPUT_FOLDER = "input_story"  # Path to the folder containing text story files
INPUT_FILE_END_WITH = ".txt"  # File extension for input story files
OUTPUT_FOLDER = "output_audio"  # Path to save the generated audio files
OUTPUT_FILE_END_WITH = ".wav"  # File extension for input story files
VOICE_FILE = "voices.json"  # Path to the voices.json file
VIBE_FILE = "vibes.json"  # Path to the vibes.json file
MAX_CHUNK_SIZE = 999  # Maximum chunk size for the text
DEFAULT_VIBE_PROMPT = """Voice Affect: Calm, composed, and reassuring; project quiet authority and confidence.\\n\\nTone: Sincere, empathetic, and gently authoritative—express genuine apology while conveying competence.\\n\\nPacing: Steady and moderate; unhurried enough to communicate care, yet efficient enough to demonstrate professionalism.\\n\\nEmotion: Genuine empathy and understanding; speak with warmth, especially during apologies (\\\"I'm very sorry for any disruption...\\\").\\n\\nPronunciation: Clear and precise, emphasizing key reassurances (\\\"smoothly,\\\" \\\"quickly,\\\" \\\"promptly\\\") to reinforce confidence.\\n\\nPauses: Brief pauses after offering assistance or requesting details, highlighting willingness to listen and support."""
API_URL = "https://www.openai.fm/api/generate"  # URL for the TTS API
API_BOUNDARY = "----WebKitFormBoundarya027BOtfh6crFn7A"  # Boundary for the form data
API_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
    "Content-Type": f"multipart/form-data; boundary={API_BOUNDARY}",
    "Accept": "*/*",
    "Origin": "https://www.openai.fm",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Dest": "empty",
    "Referer": "https://www.openai.fm/worker-444eae9e2e1bdd6edd8969f319655e70.js",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept-Language": "en-US,en;q=0.9",
    "Priority": "u=1, i"
}

# Function to display choices (voice, vibe)
def display_choices(choices, choice_type):
    print(f"\nAvailable {choice_type}s:")
    for i, choice in enumerate(choices):
        print(f"{i+1}. {choice}")

# Function to get user choice for voice and vibe
def get_user_choice(choices, choice_type):
    while True:
        try:
            choice_index = int(input(f"Enter the number for your desired {choice_type}: ")) - 1
            if 0 <= choice_index < len(choices):
                return choices[choice_index]
            else:
                print(f"Invalid {choice_type} number. Please choose from the list.")
        except ValueError:
            print("Invalid input. Please enter a number.")

# Function to format vibe prompt
def format_vibe_prompt(vibe_name, vibes_data):
    vibe_content = vibes_data.get(vibe_name)
    if vibe_content:
        return "\\n\\n".join(vibe_content)  # join vibe lines with double newline
    return None

# Function to generate filename for output
def generate_filename():
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"output_{timestamp}.wav"

# Set up the session for API calls
session = Session()

# Function to send request to the TTS API
def send_request(text: str, voice: str, vibe_prompt: str):
    data = []
    for name, value in [
        ("input", text),
        ("prompt", vibe_prompt),
        ("voice", voice.lower()),
        ("vibe", "null")
    ]:
        data.append(f"--{API_BOUNDARY}")
        data.append(f'Content-Disposition: form-data; name="{name}"\r\n')  # Added \r\n here
        data.append(value)
    data.append(f"--{API_BOUNDARY}--")
    body = "\r\n".join(data).encode('utf-8')  # Join with \r\n and encode to utf-8

    try:
        response = session.post(API_URL, headers=API_HEADERS, data=body)
        response.raise_for_status()
        if "audio/wav" in response.headers["Content-Type"]:
            audio_content = response.content
            filename = generate_filename()
            with open(filename, "wb") as f:
                f.write(audio_content)
            print(f"Audio saved to {filename}")
            return filename
        else:
            return None
    except Exception as e:
        print(e)

# Function to load voices from a JSON file
def load_voices():
    try:
        with open(VOICE_FILE) as f:
            return json.load(f)["voices"]
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

# Function to load vibes from a JSON file
def load_vibes():
    try:
        with open(VIBE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []

# Function to read the content of a text file
def read_text_from_file(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except FileNotFoundError:
        print(f"The file '{file_path}' was not found.")
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        return None

# Function to split text into smaller chunks (if needed)
def split_text_into_chunks(text, max_chunk_size=MAX_CHUNK_SIZE):
    """Split the text into chunks to avoid hitting API limits (e.g., 1000 chars max)."""
    chunks = []
    for i in range(0, len(text), max_chunk_size):
        chunks.append(text[i:i + max_chunk_size])
    return chunks

# Function to merge audio files into one
def merge_audio_files(audio_files):
    combined = AudioSegment.empty()
    for audio_file in audio_files:
        audio = AudioSegment.from_wav(audio_file)
        combined += audio
    output_filename = f"final_{generate_filename()}"
    combined.export(output_filename, format="wav")
    print(f"Merged audio saved to {output_filename}")
    return output_filename

# Clean up temporary audio files
def cleanup_temp_files(audio_files):
    for audio_file in audio_files:
        if os.path.exists(audio_file):
            os.remove(audio_file)

# Main function to process multiple story files
def process_stories():
    # Create the output folder if it doesn't exist
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)

    # Load voices and vibes data
    voices = load_voices()
    vibes_data = load_vibes()
    vibe_choices = list(vibes_data.keys())

    # Display available voices and select one
    display_choices(voices, "voice")
    selected_voice = get_user_choice(voices, "voice")

    # Display available vibes and select one
    display_choices(vibe_choices, "vibe")
    selected_vibe_name = get_user_choice(vibe_choices, "vibe")

    # Format the selected vibe prompt
    vibe_prompt = format_vibe_prompt(selected_vibe_name, vibes_data)
    if vibe_prompt is None:
        print("Vibe prompt not found. Using default prompt.")
        vibe_prompt = DEFAULT_VIBE_PROMPT

    # Loop through each story file in the 'INPUT_STORY' folder
    story_files = [f for f in os.listdir(INPUT_FOLDER) if f.endswith(INPUT_FILE_END_WITH)]
    for i, story_file in enumerate(story_files, start=1):
        file_path = os.path.join(INPUT_FOLDER, story_file)
        text = read_text_from_file(file_path)

        if text:
            # Split the text into chunks if it's too long
            chunks = split_text_into_chunks(text)

            # Temporary list to store chunked audio files
            temp_audio_files = []

            # Send each chunk to the API and save the returned audio file
            for chunk in chunks:
                audio_file = send_request(chunk, selected_voice, vibe_prompt)
                if audio_file:
                    temp_audio_files.append(audio_file)

            # Merge all chunked audio files into one final audio
            if temp_audio_files:
                final_audio_file = merge_audio_files(temp_audio_files)

                # Move the final audio file to the 'OUTPUT_AUDIO' folder and rename it
                final_audio_filename = os.path.join(OUTPUT_FOLDER, f"{os.path.splitext(story_file)[0]}_{i}{OUTPUT_FILE_END_WITH}")
                os.rename(final_audio_file, final_audio_filename)

                # Clean up the temporary audio files
                cleanup_temp_files(temp_audio_files)

                print(f"Final audio for {story_file} saved as {final_audio_filename}")
            else:
                print(f"No audio generated for {story_file}.")
        else:
            print(f"Could nott read text from {story_file}. Skipping.")

if __name__ == "__main__":
    process_stories()
