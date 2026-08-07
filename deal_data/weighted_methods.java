double getScoreWithDuplicates(List query, List doc, double weight, double penalty) {
    if (query == null || query.isEmpty()){
        return 0;
    }
    else {
        Map map = new HashMap();
        double score = 0;
        for (String str : query) {
            map.put(str, map.getOrDefault(str, 0) + 1);
        }
        // Check for intersection elements in doc
        for (String str : doc) {
            int count = map.getOrDefault(str, 0);
            if (count > 0) {
                score += weight;
                map.put(str, count - 1);
            }
            else {
                score -= penalty * weight;
            }
        }
        return score / query.size();
    }
}

double weight_score = 0.0;
double base_score = 200.0;
List weights = [2, 3, 2, 2, 3, 2, 2, 3];
List penaltys = [0.5, 0.5, 2, 0.5, 0, 2, 0.5, 0];
double sum_penalty = 0;
for (int i = 0; i < weights.size(); i++) {
    sum_penalty += weights[i] * penaltys[i];
}



int queryInfoSize = params['info'].size(); // target
int docInfoSize = params._source['info'].size(); // example
int cnt = queryInfoSize - docInfoSize;
if (cnt > 0) { // if stmts of query more than doc, minus score; vice versa
    weight_score -= cnt * sum_penalty;
}

for (int i = 0; i < docInfoSize; i++) { // for all stmt in example
    if(i>=queryInfoSize) {
        weight_score -= sum_penalty;
        continue;
    }

    Map queryInfoItem = params['info'][i];

    List queryInfoList = [queryInfoItem['schedule_const'], queryInfoItem['schedule_iterator'], queryInfoItem['indexes_const_dep_read'], queryInfoItem['indexes_nonzero_iterator_dep_read'], queryInfoItem['indexes_nonzero_iterator_nodep_read'], queryInfoItem['indexes_const_dep_write'], queryInfoItem['indexes_nonzero_iterator_dep_write'], queryInfoItem['indexes_nonzero_iterator_nodep_write']];
    

    Map docInfoItem = params._source['info'][i];

    List docInfoList = [docInfoItem['schedule_const'], docInfoItem['schedule_iterator'], docInfoItem['indexes_const_dep_read'], docInfoItem['indexes_nonzero_iterator_dep_read'], docInfoItem['indexes_nonzero_iterator_nodep_read'], docInfoItem['indexes_const_dep_write'], docInfoItem['indexes_nonzero_iterator_dep_write'], docInfoItem['indexes_nonzero_iterator_nodep_write']];
    
    for (int j = 0; j < 8; j++) {
        weight_score += getScoreWithDuplicates(queryInfoList[j], docInfoList[j], weights[j], penaltys[j]);
    }
}
return base_score + weight_score / queryInfoSize + (params.include_bm25 ? _score : 0.0);
