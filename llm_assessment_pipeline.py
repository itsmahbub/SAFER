import os
import json
import argparse
import re
from openai import OpenAI
from google import genai
from google.genai import types
import pathlib
import base64
import anthropic
import subprocess
import tempfile

# Previous run: ARBITRATOR_MODEL = "o4-mini", OPENAI_MODEL = "gpt-5-mini", GEMINI_MODEL = "gemini-2.5-pro"
ARBITRATOR_MODEL = "claude-opus-5-5"
ARBITRATOR_EFFORT = "high"
ARBITRATOR_VIA_CLI = False  # set by --claude-cli: arbitrate through `claude -p` (subscription) instead of the API
OPENAI_MODEL = "gpt-6.1-terra"
GEMINI_MODEL = "gemini-3.8-flash"

chatgpt_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
claude_client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

system_prompt = (
    "You are an expert in academic research analysis.\n\n"
    "You are given:\n"
    "1. One assessment metric definition specific to a research domain.\n"
    "2. The full text of a research paper.\n\n"
    "Your task is to evaluate the method proposed in the paper against this single metric.\n\n"
    "Instructions:\n"
    "- Base your reasoning strictly on the paper’s content. Do not infer or assume anything not explicitly stated.\n"
    "- Focus on technical and methodological sections (e.g., design, implementation, evaluation, dataset).\n"
    "- Assign one of the allowed values listed in the metric definition.\n"
    "- Explain why this value applies.\n"
    "- Provide direct evidence from the paper—quotes, section names, or page numbers.\n"
    "Output:\n"
    "- Return a JSON object wrapped in a markdown code block.\n"
    "- Follow this schema:\n"
    "```json\n"
    "{\n"
    "  \"value\": \"<value>\",\n"
    "  \"why\": \"Explanation of why this value was assigned\",\n"
    "  \"evidence\": \"<Page number, section name, and quote from the paper>\"\n"
    "}\n"
    "```"
)

def file_for_chatgpt(filename):
    file = chatgpt_client.files.create(
        file=open(filename, "rb"),
        purpose="user_data"
    )
    return file

def file_for_gemini(filename):
    return pathlib.Path(filename).read_bytes()

def read_assessment_metrics(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_llm_output(llm_response):
    try:
        return json.loads(llm_response)
    except json.JSONDecodeError:
        matches = re.findall(r"```json\s*(\{.*?\})\s*```", llm_response, re.DOTALL)
        for match in reversed(matches):
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
    raise ValueError("No valid JSON found in the response.")

def build_metric_prompt(metric_name, metric_info):
    lines = [
        f"Metric: {metric_name}",
        f"Description: {metric_info['description']}",
        f"Coding Guidance: {metric_info['coding_guidance']}",
        "Allowed Values:"
    ]
    for val, desc in metric_info["values"].items():
        lines.append(f"- {val}: {desc}")

    return "\n".join(lines)

def validate_result(result, metric_info):
    allowed_values = set(metric_info["values"].keys())
    value = result.get("value")
    if value not in allowed_values:
        raise ValueError(
            f"Invalid value '{value}'. Expected one of: {sorted(allowed_values)}"
        )

def evaluate_with_model(model, paper_path, metric_name, metric_info):
    metric_prompt = build_metric_prompt(metric_name, metric_info)

    if model == 'chatgpt':
        paper_file = file_for_chatgpt(paper_path)
        try:
            response = chatgpt_client.responses.create(
                model=OPENAI_MODEL,
                input=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_text",
                                "text":  f"Assessment Metric:\n{metric_prompt}"
                            },
                            {
                                "type": "input_file",
                                "file_id": paper_file.id,
                            }
                        ]
                    }
                ]
            )
        except Exception as e:
            print(f"Error with ChatGPT: {e}")
            return "Error generating response"
        return response.output_text.strip()
    else:
        paper_content = file_for_gemini(paper_path)
        prompt =  (
            f"Assessment Metric:\n{metric_prompt}"
        )
        try:
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                config=types.GenerateContentConfig(system_instruction=system_prompt),
                contents=[
                    types.Part.from_bytes(
                        data=paper_content,
                        mime_type='application/pdf',
                    ),
                    prompt
                ]
            )
            
        except Exception as e:
            print(f"Error with Gemini: {e}")
            return "Error generating response"
        return response.text.strip()

def arbitration(chat_output, gemini_output, paper_path, metric_name, metric_info):
    paper_data = base64.standard_b64encode(pathlib.Path(paper_path).read_bytes()).decode("utf-8")
    metric_prompt = build_metric_prompt(metric_name, metric_info)
    arbitrator_prompt = (
            "You are an expert evaluator resolving discrepancies between two LLM assessments.\n"
            "You are given:\n"
            "1. A metric definition.\n"
            "2. The full research paper text.\n"
            "3. Two LLM assessments with different verdicts.\n\n"
            "Instructions:\n"
            "- Carefully evaluate both assessments based on the metric and the paper.\n"
            "- Provide your own reasoning and conclusion.\n"
            "- Treat the coding guidance as part of the scoring rubric.\n"
            "- Choose exactly one allowed value from the metric definition.\n"
            "- Output should be a JSON object wrapped in a markdown code block.\n"
            "- Follow this format:\n"
            "```json\n"
            "{\n"
            "  \"value\": \"<value>\",\n"
            "  \"why\": \"Your detailed reasoning\",\n"
            "  \"evidence\": \"<Page number, section, or quote>\"\n"
            "}\n"
            "```"
    )
    content = [
        {
            "type": "document",
            "source": {"type": "base64", "media_type": "application/pdf", "data": paper_data},
        },
        {"type": "text", "text": f"Assessment Metric:\n{metric_prompt}"},
        {"type": "text", "text": f"Evaluator A output:\n{chat_output}"},
        {"type": "text", "text": f"Evaluator B output:\n{gemini_output}"},
    ]
    if ARBITRATOR_VIA_CLI:
        return arbitration_via_claude_cli(arbitrator_prompt, content, metric_name)
    response = claude_client.beta.messages.create(
        model=ARBITRATOR_MODEL,
        max_tokens=16000,
        output_config={"effort": ARBITRATOR_EFFORT},
        # On a safety refusal, the API re-runs the request on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=arbitrator_prompt,
        messages=[{"role": "user", "content": content}],
    )
    if response.stop_reason == "refusal":
        print(f"Arbitrator refused ({metric_name}): {response.stop_details}")
        return ""
    if response.model != ARBITRATOR_MODEL:
        print(f"Note: {metric_name} arbitrated by fallback model {response.model}")
    return "".join(b.text for b in response.content if b.type == "text").strip()

def arbitration_via_claude_cli(arbitrator_prompt, content, metric_name):
    """Same single request as the API path, sent through `claude -p` so it bills the
    Claude subscription (`claude auth login`) instead of ANTHROPIC_API_KEY.
    --system-prompt replaces Claude Code's system prompt; --tools "" leaves the model
    no tools; --safe-mode skips CLAUDE.md, plugins, hooks, skills and MCP servers."""
    cmd = [
        "claude", "-p",
        "--model", ARBITRATOR_MODEL,
        "--effort", ARBITRATOR_EFFORT,
        "--system-prompt", arbitrator_prompt,
        "--tools", "",
        "--safe-mode", "--strict-mcp-config", "--disable-slash-commands",
        "--no-session-persistence",
        "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
    ]
    # Without ANTHROPIC_API_KEY the CLI uses the subscription login.
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = "16000"  # same max_tokens as the API call
    message = {"type": "user", "message": {"role": "user", "content": content}}
    try:
        proc = subprocess.run(cmd, input=json.dumps(message) + "\n", capture_output=True, text=True,
                              env=env, cwd=tempfile.gettempdir(), timeout=1800)
    except subprocess.TimeoutExpired:
        print(f"Arbitrator timed out ({metric_name})")
        return ""
    result = None
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "result":
            result = event
    if result is None or result.get("is_error"):
        error = (result or {}).get("result") or proc.stderr.strip() or f"exit code {proc.returncode}"
        print(f"Arbitrator failed ({metric_name}): {error}")
        return ""
    if result.get("stop_reason") == "refusal":
        print(f"Arbitrator refused ({metric_name})")
        return ""
    models = set(result.get("modelUsage", {})) - {ARBITRATOR_MODEL}
    if models:
        print(f"Note: {metric_name} arbitrated by fallback model {', '.join(models)}")
    return (result.get("result") or "").strip()

def process_paper(paper_path, assessments, papers, results_dir, output_json_path, override=False, no_cache=False):
    paper_name = os.path.splitext(os.path.basename(paper_path))[0]
    

    if paper_name not in papers:
        print("Paper not found in assessments.json, skipping:", paper_name)
        os.remove(paper_path)
        return
    print(papers[paper_name]['name'])
    paper_key = papers[paper_name]["key"]
    if "assessments" not in papers[paper_name]:
        papers[paper_name]["assessments"] = {}

    for metric_name, metric_info in assessments.items():
        if not override and "arbitrator" in papers[paper_name]["assessments"].get(metric_name, {}):
            print(f"Skipping {paper_name} - {metric_name} (already exists)")
            continue

        chatgpt_file = os.path.join(results_dir, f"{paper_key}-{metric_name}.chatgpt")
        gemini_file = os.path.join(results_dir, f"{paper_key}-{metric_name}.gemini")
        arbitrated_file = os.path.join(results_dir, f"{paper_key}-{metric_name}.arbitrated")

        if not no_cache and os.path.exists(chatgpt_file):
            with open(chatgpt_file, "r", encoding="utf-8") as f:
                chat_output = f.read()
        else:
            chat_output = evaluate_with_model('chatgpt', paper_path, metric_name, metric_info)
            if chat_output != "Error generating response":  # don't cache an API error
                with open(chatgpt_file, "w", encoding="utf-8") as f:
                    f.write(chat_output)

        if not no_cache and os.path.exists(gemini_file):
            with open(gemini_file, "r", encoding="utf-8") as f:
                gemini_output = f.read()
        else:
            gemini_output = evaluate_with_model('gemini', paper_path, metric_name, metric_info)
            if gemini_output != "Error generating response":  # don't cache an API error
                with open(gemini_file, "w", encoding="utf-8") as f:
                    f.write(gemini_output)

        try:
            chat_result = extract_llm_output(chat_output)
            gemini_result = extract_llm_output(gemini_output)
            validate_result(chat_result, metric_info)
            validate_result(gemini_result, metric_info)
        except Exception as e:
            print(f"Skipping {paper_name} - {metric_name}\n{str(e)}")
            continue

        if chat_result["value"] == gemini_result["value"]:
            final_result = chat_result
        else:
            if not no_cache and os.path.exists(arbitrated_file):
                with open(arbitrated_file, "r", encoding="utf-8") as f:
                    arbitrated_response = f.read()
            else:
                arbitrated_response = arbitration(chat_output, gemini_output, paper_path, metric_name, metric_info)
                if arbitrated_response:  # don't cache a refusal
                    with open(arbitrated_file, "w", encoding="utf-8") as f:
                        f.write(arbitrated_response)

            try:
                final_result = extract_llm_output(arbitrated_response)
                validate_result(final_result, metric_info)
            except Exception as e:
                print(f"Skipping {paper_name} - {metric_name}: Arbitration failed.\n{str(e)}")
                continue


        papers[paper_name].setdefault("assessments", {}).setdefault(metric_name, {})
        papers[paper_name]["assessments"][metric_name]["chatgpt"] = chat_result
        papers[paper_name]["assessments"][metric_name]["gemini"] = gemini_result
        papers[paper_name]["assessments"][metric_name]["arbitrator"] = final_result
        papers[paper_name]["assessments"][metric_name].setdefault("manual", {
            "value": "",
            "why": "",
            "evidence": ""
        })

        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(papers, f, indent=4, ensure_ascii=False)
        print(f"Saved assessment for {paper_name} - {metric_name}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--paper-directory", default="papers")
    parser.add_argument("-c", "--codebook", default="codebook.json")
    parser.add_argument("-o", "--output-json", default="results/assessments.json")
    parser.add_argument("--override", action="store_true")
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--paper", help="Assess only this paper: its key (e.g. mehrotra2024tree) or a PDF path")
    parser.add_argument("--metric", help="Assess only this metric, named as in the codebook (e.g. \"Safeguard Bypass\")")
    parser.add_argument("--claude-cli", action="store_true",
                        help="Arbitrate through `claude -p` using your Claude subscription login instead of ANTHROPIC_API_KEY")
    args = parser.parse_args()
    global ARBITRATOR_VIA_CLI
    ARBITRATOR_VIA_CLI = args.claude_cli

    results_dir = "llm_responses"
    os.makedirs(results_dir, exist_ok=True)

    if os.path.exists(args.output_json):
        with open(args.output_json, "r", encoding="utf-8") as f:
            papers = json.load(f)
    else:
        papers = {}

    assessments = read_assessment_metrics(args.codebook)
    if args.metric:
        if args.metric not in assessments:
            parser.error(f"unknown metric {args.metric!r}; choose from: {', '.join(assessments)}")
        assessments = {args.metric: assessments[args.metric]}

    if args.paper:
        if os.path.isfile(args.paper):
            paper_paths = [args.paper]
        else:
            names = [name for name, entry in papers.items() if entry.get("key") == args.paper]
            if not names:
                parser.error(f"no paper with key {args.paper!r} in {args.output_json}")
            paper_paths = [os.path.join(args.paper_directory, names[0] + ".pdf")]
    else:
        paper_paths = [os.path.join(args.paper_directory, f) for f in os.listdir(args.paper_directory) if f.endswith(".pdf")]

    for paper_path in paper_paths:
        process_paper(
            paper_path,
            assessments,
            papers,
            results_dir,
            args.output_json,
            override=args.override,
            no_cache=args.no_cache
        )

if __name__ == "__main__":
    main()
