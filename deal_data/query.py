import json
import warnings

from elasticsearch import Elasticsearch, helpers
from elasticsearch.exceptions import ElasticsearchWarning

warnings.simplefilter("ignore", ElasticsearchWarning)


def retrieval_process(
    target_info,
    es_host="http://localhost:9200",
    index_name="looprag",
    search_size=10,
    retrieval_method="LAScore",
):
    """Retrieve example SCoPs from Elasticsearch.

    Three scoring modes are supported, matching the paper:
      - "LAScore": BM25 + loop-feature weighted score (loop-aware algorithm)
      - "weight": loop-feature weighted score only (LAScore w/o BM25)
      - "bm25": plain BM25
    """
    es = Elasticsearch([es_host])

    if retrieval_method in ("LAScore", "weight"):
        with open("./deal_data/weighted_methods.java", "r") as f:
            weighted_methods = f.read()

        search_query = {
            "size": search_size,
            "query": {
                "function_score": {
                    "query": {
                        "bool": {
                            "must": [
                                {
                                    "match": {
                                        "code": {
                                            "query": target_info["code"],
                                            "boost": 1,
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
                                    "params": {
                                        **target_info,
                                        "include_bm25": retrieval_method == "LAScore",
                                    },
                                }
                            }
                        }
                    ],
                    "boost_mode": "replace",
                }
            },
        }
    else:  # plain BM25
        search_query = {
            "size": search_size,
            "query": {
                "bool": {
                    "must": [
                        {
                            "match": {
                                "code": {
                                    "query": target_info["code"],
                                    "boost": 1,
                                }
                            }
                        }
                    ]
                }
            },
        }

    try:
        res = es.search(index=index_name, body=search_query, request_timeout=120)
        return res["hits"]["hits"]
    except Exception:
        raise ValueError("ES search retrieve failed.") from e
