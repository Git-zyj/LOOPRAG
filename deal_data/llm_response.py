import math
import os
import random
import re
import time

import numpy as np
from openai import (
    APIError,
    APIConnectionError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

from .data_deal import extract_and_concatenate


def _env(key, default=None):
    return os.environ.get(key, default)


# Model configuration. Never commit real API keys: configure them through
# environment variables (or edit this dictionary locally).
llms_dict = {
    "gpt-4o": {
        "api_key": _env("LOOPRAG_OPENAI_API_KEY", _env("OPENAI_API_KEY", "")),
        "base_url": _env("LOOPRAG_OPENAI_BASE_URL", _env("OPENAI_BASE_URL", "https://api.openai.com/v1")),
        "model": "gpt-4o-2024-08-06",
    },
    "deepseek-r1": {
        "api_key": _env("LOOPRAG_DEEPSEEK_API_KEY", _env("DEEPSEEK_API_KEY", "")),
        "base_url": _env("LOOPRAG_DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        "model": "deepseek-reasoner",
    },
    "deepseek-v3": {
        "api_key": _env("LOOPRAG_DEEPSEEK_API_KEY", _env("DEEPSEEK_API_KEY", "")),
        "base_url": _env("LOOPRAG_DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        "model": _env("LOOPRAG_DEEPSEEK_V3_MODEL", "deepseek-chat"),
    },
}


def get_llm_response(llm, new_massages, max_retries=3, initial_retry_delay=10):
    """Get an LLM response with retry and exponential backoff."""
    client = OpenAI(api_key=llms_dict[llm]["api_key"], base_url=llms_dict[llm]["base_url"])
    retry_delay = initial_retry_delay

    for attempt in range(max_retries + 1):  # +1 for the initial attempt
        try:
            response = client.chat.completions.create(
                model=llms_dict[llm]["model"],
                messages=[
                    {"role": "system", "content": "You are a helpful compiler"},
                ] + new_massages,
                stream=False,
                temperature=0,
            )
            return response.choices[0].message.content

        except InternalServerError as e:
            if attempt == max_retries:
                raise Exception(f"API server error after {max_retries} retries") from e
            print(f"Server error, retrying in {retry_delay} seconds... (Attempt {attempt + 1}/{max_retries})")

        except (RateLimitError, APIConnectionError) as e:
            if attempt == max_retries:
                raise Exception(f"Rate limit/connection error after {max_retries} retries") from e
            print(f"Rate limit/connection issue, retrying in {retry_delay} seconds... (Attempt {attempt + 1}/{max_retries})")

        except APIError as e:
            if attempt == max_retries:
                raise Exception(f"API error after {max_retries} retries") from e
            print(f"API error, retrying in {retry_delay} seconds... (Attempt {attempt + 1}/{max_retries})")

        except Exception as e:
            # Non-retryable errors fail immediately.
            raise Exception(f"Non-retryable error occurred: {str(e)}") from e

        time.sleep(retry_delay)
        retry_delay *= 2  # exponential backoff

    raise Exception("Unexpected error - max retries reached but no exception was caught")


def llm_rerank(llm, search_code, examples):
    prompt_rerank = f"""
Target code:
```c
{search_code}
```
As a compiler, in order to learn the meaning-preserving loop transformation methods to improve the performance of the above target C code, rerank these 10 examples below based on their learning value:

    """

    for i in range(len(examples)):
        prompt_rerank += f"""
Example {examples[i]["_id"]}:
```c
{examples[i]["_source"]["code"]}
```
        """

    prompt_rerank += """
The examples should be listed in descending order using their name, and the most valuable example should be listed first, and the output format should be [] > [], e.g., [Example 1_0] > [Example 2_0]. Only response the ranking results, do not say any word or explain.
    """

    message_rerank = [{"role": "user", "content": prompt_rerank}]

    response_rerank = get_llm_response(llm, message_rerank)
    response_ids = re.findall(r"\[Example ([\d_]+)\]", response_rerank, re.DOTALL)

    if not set(response_ids) == set([hit["_id"] for hit in examples]):
        supplement_list = [hit["_id"] for hit in examples if hit["_id"] not in response_ids]
        random.shuffle(supplement_list)
        response_ids += supplement_list

    return response_ids


def first_prompt(search_code: str, use_rag: bool = False, examples=[], threshold: float = np.inf, bound: int = 5000):
    """Build the first-round generation prompt (with or without demonstrations)."""
    prompt = ""
    if use_rag:
        for i, hit in enumerate(examples):
            if hit["_score"] < threshold:
                continue

            prompt += f"""
Example {hit["_id"]}:
```c
// original code
{hit["_source"]["code"]}

// optimized code
{hit["_source"]["opt_code"][:bound]}
```
            """

        prompt += f"""
Please analyze what meaning-preserving loop transformation methods are used in above examples, and tell me what you learn.

please use appropriate methods you learn from examples to improve its performance:
{search_code}

Here are some generation rules:
1. Provide only one optimized code.
2. Do not include the original C program in your response.
3. Do not define new function.
4. Existed variables do not need to be redefined. If you generate new variable for computing, please use the double type.
5. Put your code in markdown code block.
        """

    else:
        prompt = f"""
As a compiler, given the C program below, improve its performance using meaning-preserving loop transformation methods:
```c
{search_code}
```
Here are some generation rules:
1. Provide only one optimized code.
2. Do not include the original C program in your response.
3. Do not define new function.
4. Existed variables do not need to be redefined. If you generate new variable for computing, please use the double type.
5. Put your code in markdown code block.
        """

    return prompt


def get_first_optcode_from_llm(llm, use_rag, search_code, examples=[], threshold: float = np.inf, bound: int = 5000):
    """First-round generation: retrieve examples (if any) and prompt the LLM."""
    if use_rag:
        n = sum(1 for hit in examples if hit["_score"] >= threshold)
        if n:
            prompt = first_prompt(search_code, use_rag, examples, threshold, bound)
        else:
            # Fall back to the prompt without demonstrations.
            prompt = first_prompt(search_code=search_code, bound=bound)
    else:
        prompt = first_prompt(search_code=search_code, bound=bound)

    messages = [{"role": "user", "content": prompt}]
    response = get_llm_response(llm, messages)

    return response, messages


def get_newoptcode_from_llm(llm, messages: list, error: str, last_response: str, bound: int = 5000):
    """Regenerate an optimized code after a compilation error."""
    last_code, _ = extract_and_concatenate(last_response)

    massage = f"""
```c
{last_code}
```
The above optimized code did a wrong transformation from the source code, resulting in a compilation error.
This is the compiler error message:
```c
{error[:bound]}
```
Please check the optimized code and regenerate it.
Do not define a new function. The original variable does not need to be redefined. If you generate a new variable, please use the double type.
put your code in the markdown code block.
    """
    messages = messages.copy()
    messages.append({"role": "assistant", "content": last_response})
    messages.append({"role": "user", "content": massage})
    new_response = get_llm_response(llm, messages)

    return new_response


def get_final_code_from_llm(llm, search_code: str, feedback_list: list) -> str:
    """Generate the final code using testing results and performance rankings as feedback."""
    prompt = ""
    for time, idx, feedback in feedback_list:
        if idx not in ["original", "final"]:
            if not math.isinf(time):
                prompt += f"""
Available Example [{idx}]:
```c
{feedback}
```
                """
            else:
                prompt += f"""
Failed Example [{idx}]:
```c
{feedback}
```
                """

    prompt += f"""
The above examples are optimized by LLMs using meaning-preserving loop transformation methods.
Available examples pass compilation, execution and euqivalence checks; failed examples do not.
Here is the original code:
```c
{search_code}
```
    """

    rank_fails = []
    rank_success = []

    for time, idx, feedback in feedback_list:
        if idx != "final":
            if not math.isinf(time):
                rank_success.append(idx)
            else:
                rank_fails.append(idx)

    if len(rank_success) > 1:
        prompt += """
Performance rank result ('>' means better than):
        """
        prompt += " > ".join(rank_success) + "\n"
        prompt += "Failed: " + ", ".join(rank_fails) + "\n"
        prompt += f"""
Task:
Analyze why available examples succeeded and failed examples broke correctness. Improve the performance of original code using the highest-impact meaning-preserving loop transformation methods learnt from the ranked examples.
        """
    else:
        prompt = f"""
As a compiler, given the C program below, improve its performance using meaning-preserving loop transformation methods:
```c
{search_code}
```
        """

    prompt += f"""
Here are some generation rules:
1. Provide only one optimized code.
2. Do not include the original C program in your response.
3. Do not define new function.
4. Existed variables do not need to be redefined. If you generate new variable for computing, please use the double type.
5. Put your code in markdown code block.
    """

    messages = [{"role": "user", "content": prompt}]
    response = get_llm_response(llm, messages)

    return response, messages
