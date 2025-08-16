import argparse
import sys

# It's good practice to wrap imports that might fail
try:
    from process_audio import run_processing_pipeline
    from generate_audio import run_generation_pipeline
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Please ensure process_audio.py and generate_audio.py are in the same directory.")
    sys.exit(1)

def main():
    """
    Main CLI entrypoint for the audio collage tool.
    """
    parser = argparse.ArgumentParser(
        description="A tool to create vocal collages from audio files.",
        formatter_class=argparse.RawTextHelpFormatter # For better help text formatting
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="Available commands")

    # --- Process Command ---
    process_parser = subparsers.add_parser(
        "process",
        help="Process a new audio file to extract word samples.",
        description="Takes an audio file, separates vocals, transcribes words, and saves them as samples."
    )
    process_parser.add_argument(
        "filepath",
        type=str,
        help="Path to the audio file to process."
    )

    # --- Generate Command ---
    generate_parser = subparsers.add_parser(
        "generate",
        help="Generate a new audio collage from a sentence.",
        description="Assembles a new audio track from existing word samples based on an input sentence."
    )
    generate_parser.add_argument(
        "sentence",
        type=str,
        help="The sentence to generate (e.g., \"hello world\")."
    )

    args = parser.parse_args()

    # --- Execute Command ---
    if args.command == "process":
        run_processing_pipeline(args.filepath)
    elif args.command == "generate":
        run_generation_pipeline(args.sentence)
    else:
        # This case should not be reached due to `required=True`
        parser.print_help()

if __name__ == "__main__":
    main()
