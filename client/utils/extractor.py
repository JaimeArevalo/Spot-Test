import ollama
import os


class CommandExtractor:
    _instance = None

    def __new__(
        cls,
        model_name: str = "gemma2:2b",
        ollama_host: str = "ollama",
        ollama_port: int = 11434,
    ):
        if cls._instance is None:
            cls._instance = super().__new__(cls)

            ollama_host_url = os.getenv(
                "OLLAMA_HOST", f"http://{ollama_host}:{ollama_port}"
            )
            cls._instance.client = ollama.Client(host=ollama_host_url)
            cls._instance.model_name = model_name
            cls._instance.ollama_host = ollama_host
            cls._instance.ollama_port = ollama_port
            cls._instance.valid_commands = cls._instance.load_valid_commands()
            cls._instance.prompt_template = cls._instance.create_prompt_template()
        return cls._instance

    def load_valid_commands(self):
        commands_path = os.path.join(os.path.dirname(__file__), "spot_commands.txt")
        try:
            with open(commands_path, "r") as file:
                return [cmd.strip() for cmd in file.readlines() if cmd.strip()]
        except FileNotFoundError:
            print(f"Warning: Command list not found at {commands_path}")
            return []

    def create_prompt_template(self):
        return f"""
        You are a command extraction assistant for the Boston Dynamics Spot robot.
        Your task is to extract ALL valid commands from the user's instruction in the **logical order of execution**, but only if the commands are **explicitly mentioned**.

        Here is the list of valid commands:
        {", ".join(self.valid_commands)}

        Instructions:
        1. Extract ALL valid commands mentioned **explicitly** in the instruction.
        2. Determine the **logical order of execution** using connectors like "before", "after", "as", "as soon as" etc.
        3. Do **not** infer previous actions or states (e.g., don't assume "sit down" if it's not present).
        4. Output ONLY the command names separated by commas — no additional text.
        5. If no valid commands are found, output "unknown".

        Examples:
        Input: "Spot get up and dance"
        Output: get up,dance

        Input: "Sit down then turn left and wave"
        Output: sit down,turn left,wave

        Input: "Before jumping turn left"
        Output: turn left,jump

        Input: "Hello how are you"
        Output: unknown

        Input: "As soon as you get up, start to jump"
        Output: get up,jump

        Input: {{user_input}}
        Output:
        """

    def extract_commands(self, text):
        if not text.strip():
            print("No text provided for command extraction")
            return []

        prompt = self.prompt_template.format(user_input=text)

        try:
            response = self.client.chat(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                options={
                    "num_predict": 150  
                },
            )
            response_text = response["message"]["content"].strip().lower()

            if response_text == "unknown":
                print("No valid commands found in the text")
                return []

            # Split by comma and clean up each command
            commands = [cmd.strip() for cmd in response_text.split(",") if cmd.strip()]

            # Validate each command against the valid commands list
            valid_commands = []
            for command in commands:
                if command in self.valid_commands:
                    valid_commands.append(command)
                    print(f"Valid command found: {command}")
                else:
                    print(
                        f"Extracted command '{command}' is not in valid commands list"
                    )

            print(f"Total valid commands extracted: {len(valid_commands)}")
            return valid_commands

        except Exception as e:
            print(f"Error extracting commands: {e}")
            if "Failed to connect to Ollama" in str(e):
                return "OLLAMA_CONNECTION_ERROR"
            return []


extractor = CommandExtractor()
