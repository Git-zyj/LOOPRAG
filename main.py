import argparse

if __name__ == "__main__":
    argparser = argparse.ArgumentParser()
    argparser.add_argument(
        "-b", 
        "--benchmark",
        type=str,
        default="polybench",
        choices=["polybench", "lore", "tsvc"],
    )
    argparser.add_argument(
        "--search_size", type=int, default=3, help="number of retrieval results(TODO: only support 3 now)"
    )
    argparser.add_argument(
        "--method_num", type=int, default=3, help="base number of methods to generate(TODO: only support fixed 3, and finnaly get 2*3+1=7 now)"
    )
    argparser.add_argument(
        "--bound",
        type=int,
        default=None,
        help="max length of optimized code or error info sent to llm(TODO: no such limit needed for the newest llms)",
    )
    argparser.add_argument(
        "--use_rag", 
        action="store_true", 
        help="use rag"
    )
    argparser.add_argument(
        "-s", 
        "--scoring", 
        type=str,
        default="bm25",
        help="scoring methods for retrival (need --use_rag as prerequisite). LAScore:loop-aware, weight:loop-aware w/o bm25, bm25:bm25.", 
        choices=["LAScore", "weight", "bm25"],
    )
    argparser.add_argument(
        "--reranking", 
        type=str,
        default="serial",
        help="reranking methods after retrival (need --use_rag as prerequisite). serial:first 3, hybrid:rerank+random choose 3.",
        choices=["serial", "hybrid"],
    )
    argparser.add_argument(
        "--rerag", 
        action="store_true", 
        help="reuse retrival result for fast re-experiment (need --use_rag as prerequisite)"
    )
    argparser.add_argument(
        "--llm",
        type=str,
        default="gpt-4o",
        help="choose llm. Deepseek-v3 means deepseek-v3-0324 and gpt-4o means gpt-4o-2024-08-06)",
        choices=["gpt-4o", "deepseek-r1", "deepseek-v3"],
    )
    argparser.add_argument(
        "--es_host", type=str, default="http://10.214.241.234:9210"
    )
    argparser.add_argument(
        "-i", 
        "--index_name", 
        type=str, 
        default="polycoder", 
        choices=["polycoder", "colagen"], 
        help="TODO: choose another name for our loop generator, use 'polycoder' temporarily"
    )
    
    args = argparser.parse_args()
    
    
    
    # from LOOPRAG import main
    from LOOPRAG_refinal import main
    
    
    
    main(args)
