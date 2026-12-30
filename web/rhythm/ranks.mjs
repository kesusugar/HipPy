// First matching rule wins. Keep the UI and results in the same order.
export const ranks = [
 ['S','理想のフィニッシュ','#ffda68','成功5回以上、成功率80%以上、ペース一致70%以上、最終ペース3.7〜4.3回/秒',
  r=>r.good>=5 && r.rate>=.8 && r.follow>=70 && Math.abs(Math.round(r.pace*10)-40)<4],
 ['A','最高のスラップ','#ff91b0','PERFECT 3回以上、成功率70%以上',r=>r.perfect>=3 && r.rate>=.7],
 ['B','リズム音痴','#77d6ff','3回以上連続で成功',r=>r.best>=3],
 ['C','若気の至り','#83ebbd','1回以上成功',r=>r.good>0],
 ['D','Dの意志を継ぐ者','#bcbad0','成功0回',()=>true]
].map(([letter,title,color,rule,matches])=>({letter,title,color,rule,matches}))
export function rankFor(result){return ranks.find(r=>r.matches(result))}
