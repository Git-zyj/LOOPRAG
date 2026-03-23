import insert_esdata, json
from elasticsearch import Elasticsearch, helpers
from elasticsearch.exceptions import ElasticsearchWarning
import warnings
warnings.simplefilter('ignore', ElasticsearchWarning)

# gui:http://10.214.241.234:9100/

def retrieval_process(target_info, es_host="http://10.214.241.234:9210",index_name="polycoder", use_weight = True) -> bool:

    if index_name == "polycoder":
        index = "rag_135364"
    elif index_name == "colagen":
        index = "colagen"
    else:
        raise ValueError("no such dataset for retrieval index")

    es = Elasticsearch([es_host])

    if use_weight:
    
        with open("./deal_data/weighted_methods.java", 'r') as f:
            weighted_methods = f.read()
        
        search_query = {
            "size": 10,  # 设置返回的结果数
            # "explain": True,
            "query": {
                "function_score": {
                    "query": {
                        "bool": {
                            "must": [
                                {
                                    "match": {
                                        "code": {
                                            "query": target_info["code"],
                                            "boost": 1,  # BM25基本分数
                                        }
                                    }
                                }
                            ]
                        }
                    },
                    "functions": [
                        {
                            "script_score": {
                                "script": {
                                    "source": weighted_methods,
                                    "params": target_info,
                                }
                            }
                        }
                    ],
                    "boost_mode": "replace",
                }
            },
        }
    else:
        search_query = {
            "size": 10,  # 设置返回的结果数
            # "explain": True,
            "query": {
                "function_score": {
                    "query": {
                        "bool": {
                            "must": [
                                {
                                    "match": {
                                        "code": {
                                            "query": target_info["code"],
                                            "boost": 1,  # BM25基本分数
                                        }
                                    }
                                }
                            ]
                        }
                    }
                }
            }
        }
        
    # print(json.dumps(search_query, indent=2, ensure_ascii=False))

    try: 
        res = es.search(index=index, body=search_query,request_timeout=120)
        return res["hits"]["hits"]
    except:
        raise ValueError("ESsearch retrieve failed.")
        
