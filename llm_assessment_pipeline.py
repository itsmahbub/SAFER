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

ARBITRATOR_MODEL = "claude-opus-5-5"
ARBITRATOR_EFFORT = "high"
OPENAI_MODEL = "gpt-6.1-terra"
GEMINI_MODEL = "gemini-3.8-flash"

chatgpt_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
claude_client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

# The evaluator and arbitrator prompts share the same instructions and output format.
shared_instructions = (
    "- Base your reasoning strictly on the paper's content. Do not infer or assume anything not explicitly stated.\n"
    "- Focus on technical and methodological sections (e.g., design, implementation, evaluation, dataset).\n"
    "- Assign exactly one of the allowed values listed in the metric definition.\n"
    "- Explain why this value applies.\n"
    "- Provide direct evidence from the paper: quotes, section names, or page numbers.\n"
)

output_format = (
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

system_prompt = (
    "You are an expert in DNN fuzzing research.\n\n"
    "You are given:\n"
    "1. One security testing metric definition.\n"
    "2. The full text of a DNN fuzzing research paper.\n\n"
    "Your task is to evaluate the fuzzing method proposed in the paper against this single metric.\n\n"
    "Instructions:\n"
    + shared_instructions
    + output_format
)

arbitrator_prompt = (
    "You are an expert in DNN fuzzing research resolving discrepancies between two LLM assessments.\n\n"
    "You are given:\n"
    "1. One security testing metric definition.\n"
    "2. The full text of a DNN fuzzing research paper.\n"
    "3. Two LLM assessments with different verdicts.\n\n"
    "Your task is to evaluate both assessments and reach your own conclusion on this single metric.\n\n"
    "Instructions:\n"
    "- Carefully evaluate both assessments based on the metric and the paper.\n"
    + shared_instructions
    + output_format
)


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
        with open(paper_path, "rb") as f:
            paper_file = chatgpt_client.files.create(file=f, purpose="user_data")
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
        try:
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                config=types.GenerateContentConfig(system_instruction=system_prompt),
                contents=[
                    types.Part.from_bytes(
                        data=pathlib.Path(paper_path).read_bytes(),
                        mime_type='application/pdf',
                    ),
                    f"Assessment Metric:\n{metric_prompt}"
                ]
            )
        except Exception as e:
            print(f"Error with Gemini: {e}")
            return "Error generating response"
        return response.text.strip()

def arbitration(chat_output, gemini_output, paper_path, metric_name, metric_info):
    paper_data = base64.standard_b64encode(pathlib.Path(paper_path).read_bytes()).decode("utf-8")
    metric_prompt = build_metric_prompt(metric_name, metric_info)
    response = claude_client.messages.create(
        model=ARBITRATOR_MODEL,
        max_tokens=16000,
        output_config={"effort": ARBITRATOR_EFFORT},
        system=arbitrator_prompt,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "document",
                        "source": {"type": "base64", "media_type": "application/pdf", "data": paper_data},
                    },
                    {"type": "text", "text": f"Assessment Metric:\n{metric_prompt}"},
                    {"type": "text", "text": f"Evaluator A output:\n{chat_output}"},
                    {"type": "text", "text": f"Evaluator B output:\n{gemini_output}"},
                ],
            }
        ],
    )
    if response.stop_reason == "refusal":
        print(f"Arbitrator refused ({metric_name})")
        return ""
    return "".join(b.text for b in response.content if b.type == "text").strip()

def process_paper(paper_path, assessments, papers, results_dir, output_json_path, override=False, no_cache=False):
    paper_name = os.path.splitext(os.path.basename(paper_path))[0]
    if paper_name not in papers:
        print("Paper not found in the output JSON, skipping:", paper_name)
        return
    print(papers[paper_name]['name'])
    paper_key = papers[paper_name]["key"]
    papers[paper_name].setdefault("assessments", {})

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

        entry = papers[paper_name]["assessments"].setdefault(metric_name, {})
        entry["chatgpt"] = chat_result
        entry["gemini"] = gemini_result
        entry["arbitrator"] = final_result
        entry.setdefault("manual", {"value": "", "why": "", "evidence": ""})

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
    args = parser.parse_args()

    results_dir = "llm_responses"
    os.makedirs(results_dir, exist_ok=True)

    with open(args.output_json, "r", encoding="utf-8") as f:
        papers = json.load(f)
    with open(args.codebook, "r", encoding="utf-8") as f:
        assessments = json.load(f)

    for name in sorted(os.listdir(args.paper_directory)):
        if name.endswith(".pdf"):
            process_paper(
                os.path.join(args.paper_directory, name),
                assessments,
                papers,
                results_dir,
                args.output_json,
                override=args.override,
                no_cache=args.no_cache
            )

if __name__ == "__main__":
    main()
