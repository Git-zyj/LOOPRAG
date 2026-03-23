import time
from openai import OpenAI, InternalServerError, RateLimitError, APIError, APIConnectionError
import re
import random
import numpy as np
import math
from .data_deal import *

api_keys = {
    "gpt-4o": None, # replace with your own api key if needed
    "deepseek-r1": None, # replace with your own api key if needed
    "deepseek-v3": None, # replace with your own api key if needed
}

base_urls = {
    "gpt-4o": None, # replace with your own base url if needed
    "deepseek-r1": "https://api.deepseek.com",
    "deepseek-v3": "https://api.deepseek.com",
}

models = {
    "gpt-4o": "gpt-4o-2024-08-06",
    "deepseek-r1": "deepseek-reasoner",
    "deepseek-v3": "deepseek-chat",
}



def get_llm_response(llm, new_massages, max_retries=3, initial_retry_delay=10):
    """
    Get LLM response with retry mechanism for various types of errors.
    
    Args:
        llm: The LLM provider/key identifier
        new_massages: List of message dictionaries for the conversation
        max_retries: Maximum number of retry attempts
        initial_retry_delay: Initial delay between retries in seconds (will exponentially increase)
        
    Returns:
        The response content if successful
        
    Raises:
        Exception: If all retry attempts fail or for non-retryable errors
    """
    client = OpenAI(api_key=api_keys[llm], base_url=base_urls[llm])
    retry_delay = initial_retry_delay
    
    for attempt in range(max_retries + 1):  # +1 for the initial attempt
        try:
            response = client.chat.completions.create(
                model=models[llm],
                messages=[
                    {"role": "system", "content": "You are a helpful compiler"},
                ] + new_massages,
                stream=False,
                temperature=0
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
            # For other API errors that might be temporary
            if attempt == max_retries:
                raise Exception(f"API error after {max_retries} retries") from e
            print(f"API error, retrying in {retry_delay} seconds... (Attempt {attempt + 1}/{max_retries})")
            
        except Exception as e:
            # For non-retryable errors, fail immediately
            raise Exception(f"Non-retryable error occurred: {str(e)}") from e
            
        # Exponential backoff before retrying
        time.sleep(retry_delay)
        retry_delay *= 2  # Exponential backoff
        
    raise Exception("Unexpected error - max retries reached but no exception was caught")



def llm_rerank(llm, search_code, examples):

    prompt_rerank = f'''
Target code:
```c
{search_code}
```
As a compiler, in order to learn the meaning-preserving loop transformation methods to improve the performance of the above target C code, rerank these 10 examples below based on their learning value:

    '''

    for i in range(len(examples)):
        prompt_rerank += f'''
Example {examples[i]["_id"]}:
```c
{examples[i]["_source"]["code"]}
```
        '''

    prompt_rerank += '''
The examples should be listed in descending order using their name, and the most valuable example should be listed first, and the output format should be [] > [], e.g., [Example 1_0] > [Example 2_0]. Only response the ranking results, do not say any word or explain.
    '''

    message_rerank = [{"role": "user", "content": prompt_rerank}]
    
    response_rerank = get_llm_response(llm, message_rerank)
    # print(response_rerank)
    response_ids = re.findall(r'\[Example ([\d_]+)\]', response_rerank, re.DOTALL)

    if not set(response_ids) == set([hit["_id"] for hit in examples]): # if not all id is included
        supplement_list = [hit["_id"] for hit in examples if not hit["_id"] in response_ids]
        random.shuffle(supplement_list)
        response_ids += supplement_list

    # reranked_results = sorted(examples, key=lambda x: response_ids.index(x["_id"]))
    
    return response_ids

def first_prompt(search_code: str, use_rag: bool = False, examples = [], threshold: float = np.inf, bound: int = 5000):
    """
    first throw source_code into llm and get an opt_code from it.
    if use_rag is true, use rag to search and prompt making prompt from it.
    else just prompt making prompt from it.
    """
    prompt=""
    if use_rag:
        for i, hit in enumerate(examples):
            if hit["_score"] < threshold:
                continue
            
            # no need in current version
            # if hit["_source"]["opt_code"] > args.bound:
            #     print('too long for llm prompt, truncate to args.bound')
            
            prompt += f"""
Example {hit["_id"]}:
```c
// original code
{hit["_source"]["code"]}

// optimized code
{hit["_source"]["opt_code"][:bound]}
```
            """

        prompt+=f"""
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

def get_first_optcode_from_llm(llm, use_rag, search_code, examples = [], threshold: float = np.inf, bound: int = 5000):
    '''search and prompt making'''
    
    if use_rag:
        n = sum(
                1 for hit in examples if hit["_score"] >= threshold # rag可用example数量，有待调整
            )
        if n:
            prompt = first_prompt(search_code, use_rag, examples, threshold, bound)
        else:
            prompt = first_prompt(search_code=search_code, bound=bound)  #########无rag可选项，回退，基于初始prompt
    else:
        prompt = first_prompt(search_code=search_code, bound=bound)
    # print("prompt:", prompt)
    ###########################get first llm response################################
    messages = [{"role": "user", "content": prompt}]

    response = get_llm_response(llm, messages)

    # print("llm_response:\n", response)        
    
    return response, messages

####################################################
def get_newoptcode_from_llm(llm, messages: list, error: str, last_response: str, bound: int = 5000):
    """
    throw error into llm and regenerate a new optcode
    """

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
    """
    final code after time feedback to llm\n
    feedback_list: time, idx, opt_code
    """
    
    prompt = ""
    for time, idx, feedback in feedback_list:
        if not idx in ["original", "final"]:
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
        if not idx == "final":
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
    
    # with open("./r_m.txt", "a") as f:
    #     f.write(str(messages) + "\n")
    #     f.write(str(response) + "\n")
    
    return response, messages