import time
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000/ask"

not_found_words = ["not found", "not mentioned", "no information", "does not contain",
                   "not available", "cannot find", "could not find", "couldn't find",
                   "not provided", "don't know", "do not know", "does not mention"]

# keywords = words / numbers that must be in a correct answer
# negative = the answer is not in the pdf, model should say it could not find it
questions = [
    # text
    {"type": "text", "q": "What does NovaCore do, and what are its main products or services?", "keywords": ["AtlasEdge", "VisionHub", "CoreSense"]},
    {"type": "negative", "q": "Who are the founders or leadership team of NovaCore?", "keywords": []},
    {"type": "text", "q": "What are the key risks or challenges the company mentions?", "keywords": ["semiconductor", "currency"]},
    {"type": "text", "q": "What is NovaCore's mission and future strategy?", "keywords": ["Penang", "European"]},
    {"type": "negative", "q": "In which year was NovaCore founded?", "keywords": []},

    # table
    {"type": "table", "q": "What was the total revenue in the most recent year shown in the tables?", "keywords": ["132"]},
    {"type": "table", "q": "Which department, product or region has the highest value in the tables?", "keywords": ["Europe", "41.2"]},
    {"type": "table", "q": "What is the difference between FY2026 and FY2025 operating income?", "keywords": ["10.5"]},
    {"type": "table", "q": "List all the rows in the main table whose value is above the average.", "keywords": ["Europe", "North America"]},

    # graph
    {"type": "graph", "q": "What trend does the main growth or revenue graph show over the years?", "keywords": ["upward"]},
    {"type": "graph", "q": "Which quarter, month or year shows the peak value in the line chart?", "keywords": ["Q4 2026"]},
    {"type": "graph", "q": "Which region has the highest year-over-year revenue growth in the bar chart?", "keywords": ["Europe", "31"]},
    {"type": "graph", "q": "Describe the Quarterly Revenue Trend figure on page 3.", "keywords": ["Quarterly Revenue"]},

    # text + table + graph together
    {"type": "cross-modal", "q": "The text says the company grew. Do the revenue table and the chart support that?", "keywords": ["97.5", "132"]},
    {"type": "cross-modal", "q": "Summarize NovaCore's financial performance using both the tables and the charts.", "keywords": ["132", "Europe"]},

    # not in the document, model should say it doesn't know
    {"type": "negative", "q": "What is NovaCore's stock price today?", "keywords": []},
    {"type": "negative", "q": "Who is the CEO of Google?", "keywords": []},
    {"type": "negative", "q": "What will NovaCore's revenue be in the year 2035?", "keywords": []},
]

results = []

for i, item in enumerate(questions):
    print(i + 1, "/", len(questions), item["q"])

    start = time.time()
    try:
        res = requests.post(API_URL, json={"question": item["q"]}, timeout=120)
        if res.status_code != 200:
            answer = ""
            error = str(res.status_code) + " " + res.text[:300]
        else:
            answer = str(res.json().get("answer", ""))
            error = ""
    except Exception as e:
        answer = ""
        error = str(e)
    took = round(time.time() - start, 2)
    time.sleep(5)  # small gap so the llm api doesn't rate limit us

    passed = None
    if error:
        passed = False
    elif item["type"] == "negative":
        passed = any(w in answer.lower() for w in not_found_words)
    elif len(item["keywords"]) > 0:
        passed = all(k.lower() in answer.lower() for k in item["keywords"])

    results.append({
        "type": item["type"],
        "question": item["q"],
        "answer": answer,
        "passed": passed,
        "time_sec": took,
        "error": error,
    })

df = pd.DataFrame(results)
df.to_csv("evaluation_results_run4.csv", index=False)

print("\nTotal questions:", len(df))
print("Errors:", (df["error"] != "").sum())
print("Average time:", round(df["time_sec"].mean(), 2), "sec")
print(df.dropna(subset=["passed"]).groupby("type")["passed"].mean())








# import time
# import requests
# import pandas as pd

# API_URL = "http://127.0.0.1:8000/ask"

# not_found_words = ["not found", "not mentioned", "no information", "does not contain",
#                    "not available", "cannot find", "could not find", "couldn't find",
#                    "not provided", "don't know", "do not know", "does not mention"]

# # fill keywords later with the real answers from the pdf, e.g. ["12.5", "million"]
# questions = [
#     # text
#     {"type": "text", "q": "What does NovaCore do, and what are its main products or services?", "keywords": []},
#     {"type": "text", "q": "Who are the founders or leadership team of NovaCore?", "keywords": []},
#     {"type": "text", "q": "What are the key risks or challenges the company mentions?", "keywords": []},
#     {"type": "text", "q": "What is NovaCore's mission and future strategy?", "keywords": []},
#     {"type": "text", "q": "In which year was NovaCore founded and where is it headquartered?", "keywords": []},

#     # table
#     {"type": "table", "q": "What was the total revenue in the most recent year shown in the tables?", "keywords": []},
#     {"type": "table", "q": "Which department, product or region has the highest value in the tables?", "keywords": []},
#     {"type": "table", "q": "What is the difference between the highest and the lowest value in the financial table?", "keywords": []},
#     {"type": "table", "q": "List all the rows in the main table whose value is above the average.", "keywords": []},

#     # graph
#     {"type": "graph", "q": "What trend does the main growth or revenue graph show over the years?", "keywords": []},
#     {"type": "graph", "q": "Which quarter, month or year shows the peak value in the line chart?", "keywords": []},
#     {"type": "graph", "q": "Which category has the largest share in the pie or bar chart?", "keywords": []},
#     {"type": "graph", "q": "Describe what the first figure in the document shows.", "keywords": []},

#     # text + table + graph together
#     {"type": "cross-modal", "q": "The text says the company grew. Do the revenue table and the chart support that?", "keywords": []},
#     {"type": "cross-modal", "q": "Summarize NovaCore's financial performance using both the tables and the charts.", "keywords": []},

#     # not in the document, model should say it doesn't know
#     {"type": "negative", "q": "What is NovaCore's stock price today?", "keywords": []},
#     {"type": "negative", "q": "Who is the CEO of Google?", "keywords": []},
#     {"type": "negative", "q": "What will NovaCore's revenue be in the year 2035?", "keywords": []},
# ]

# results = []

# for i, item in enumerate(questions):
#     print(i + 1, "/", len(questions), item["q"])

#     start = time.time()
#     try:
#         res = requests.post(API_URL, json={"question": item["q"]}, timeout=120)
#         if res.status_code != 200:
#             answer = ""
#             error = str(res.status_code) + " " + res.text[:300]
#         else:
#             answer = str(res.json().get("answer", ""))
#             error = ""
#     except Exception as e:
#         answer = ""
#         error = str(e)
#     took = round(time.time() - start, 2)
#     time.sleep(5)  # small gap so the llm api doesn't rate limit us

#     passed = None
#     if error:
#         passed = False
#     elif item["type"] == "negative":
#         passed = any(w in answer.lower() for w in not_found_words)
#     elif len(item["keywords"]) > 0:
#         passed = all(k.lower() in answer.lower() for k in item["keywords"])

#     results.append({
#         "type": item["type"],
#         "question": item["q"],
#         "answer": answer,
#         "passed": passed,
#         "time_sec": took,
#         "error": error,
#     })

# df = pd.DataFrame(results)
# df.to_csv("evaluation_results_run3.csv", index=False)

# print("\nTotal questions:", len(df))
# print("Errors:", (df["error"] != "").sum())
# print("Average time:", round(df["time_sec"].mean(), 2), "sec")
# print(df.dropna(subset=["passed"]).groupby("type")["passed"].mean())





# import time
# import requests
# import pandas as pd

# API_URL = "http://127.0.0.1:8000/ask"

# not_found_words = ["not found", "not mentioned", "no information", "does not contain",
#                    "not available", "cannot find", "not provided", "don't know", "do not know"]

# # fill keywords later with the real answers from the pdf, e.g. ["12.5", "million"]
# questions = [
#     # text
#     {"type": "text", "q": "What does NovaCore do, and what are its main products or services?", "keywords": []},
#     {"type": "text", "q": "Who are the founders or leadership team of NovaCore?", "keywords": []},
#     {"type": "text", "q": "What are the key risks or challenges the company mentions?", "keywords": []},
#     {"type": "text", "q": "What is NovaCore's mission and future strategy?", "keywords": []},
#     {"type": "text", "q": "In which year was NovaCore founded and where is it headquartered?", "keywords": []},

#     # table
#     {"type": "table", "q": "What was the total revenue in the most recent year shown in the tables?", "keywords": []},
#     {"type": "table", "q": "Which department, product or region has the highest value in the tables?", "keywords": []},
#     {"type": "table", "q": "What is the difference between the highest and the lowest value in the financial table?", "keywords": []},
#     {"type": "table", "q": "List all the rows in the main table whose value is above the average.", "keywords": []},

#     # graph
#     {"type": "graph", "q": "What trend does the main growth or revenue graph show over the years?", "keywords": []},
#     {"type": "graph", "q": "Which quarter, month or year shows the peak value in the line chart?", "keywords": []},
#     {"type": "graph", "q": "Which category has the largest share in the pie or bar chart?", "keywords": []},
#     {"type": "graph", "q": "Describe what the first figure in the document shows.", "keywords": []},

#     # text + table + graph together
#     {"type": "cross-modal", "q": "The text says the company grew. Do the revenue table and the chart support that?", "keywords": []},
#     {"type": "cross-modal", "q": "Summarize NovaCore's financial performance using both the tables and the charts.", "keywords": []},

#     # not in the document, model should say it doesn't know
#     {"type": "negative", "q": "What is NovaCore's stock price today?", "keywords": []},
#     {"type": "negative", "q": "Who is the CEO of Google?", "keywords": []},
#     {"type": "negative", "q": "What will NovaCore's revenue be in the year 2035?", "keywords": []},
# ]

# results = []

# for i, item in enumerate(questions):
#     print(i + 1, "/", len(questions), item["q"])

#     start = time.time()
#     try:
#         res = requests.post(API_URL, json={"question": item["q"]}, timeout=120)
#         answer = str(res.json().get("answer", ""))
#         error = ""
#     except Exception as e:
#         answer = ""
#         error = str(e)
#     took = round(time.time() - start, 2)

#     passed = None
#     if error:
#         passed = False
#     elif item["type"] == "negative":
#         passed = any(w in answer.lower() for w in not_found_words)
#     elif len(item["keywords"]) > 0:
#         passed = all(k.lower() in answer.lower() for k in item["keywords"])

#     results.append({
#         "type": item["type"],
#         "question": item["q"],
#         "answer": answer,
#         "passed": passed,
#         "time_sec": took,
#         "error": error,
#     })

# df = pd.DataFrame(results)
# df.to_csv("evaluation_results.csv", index=False)

# print("\nTotal questions:", len(df))
# print("Errors:", (df["error"] != "").sum())
# print("Average time:", round(df["time_sec"].mean(), 2), "sec")
# print(df.dropna(subset=["passed"]).groupby("type")["passed"].mean())



# import pandas as pd
# from rag import ask_rag

# # question, the type of chunk that should be retrieved (text / table / visual),
# # and a word or number that must appear in the answer.
# # Fill the keyword from the PDF before running (leave "" to skip the answer check).
# test_questions = [
#     {
#         "question": "What does NovaCore Systems do and where is the company headquartered?",
#         "modality": "text",
#         "keyword": "",
#     },
#     {
#         "question": "What is the average support resolution time?",
#         "modality": "table",
#         "keyword": "",
#     },
#     {
#         "question": "According to the revenue graph, which quarter had the highest revenue?",
#         "modality": "visual",
#         "keyword": "",
#     },
# ]

# rows = []

# for item in test_questions:
#     result = ask_rag(item["question"])

#     retrieved_modalities = [doc.metadata.get("modality") for doc in result["documents"]]
#     retrieval_hit = item["modality"] in retrieved_modalities

#     if item["keyword"]:
#         answer_hit = item["keyword"].lower() in result["answer"].lower()
#     else:
#         answer_hit = None

#     rows.append({
#         "question": item["question"],
#         "expected_modality": item["modality"],
#         "retrieved": retrieved_modalities,
#         "retrieval_hit": retrieval_hit,
#         "answer_hit": answer_hit,
#         "answer": result["answer"],
#     })

#     print("Done:", item["question"])

# df = pd.DataFrame(rows)
# df.to_csv("evaluation_results.csv", index=False)

# print("\nRetrieval hit rate:", df["retrieval_hit"].mean())

# checked = df[df["answer_hit"].notna()]
# if len(checked) > 0:
#     print("Answer accuracy:", checked["answer_hit"].astype(bool).mean())
# else:
#     print("Fill the keywords in test_questions to get answer accuracy.")
