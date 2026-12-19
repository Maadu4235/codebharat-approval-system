import math, re
from collections import Counter, defaultdict

TRAINING = {
"it_hardware":["new laptop crashing need replacement","monitor screen display for developer","headsets for support team calls","server storage ssd printer charger","keyboard mouse computer accessories"],
"furniture":["office chairs for meeting room","standing desk table furniture","whiteboard for lab discussion","lobby sofa chairs furniture"],
"software":["software licence subscription renewal","cloud analytics dashboard subscription","hr data software platform","application license users renewal"],
"office":["stationery paper visitor passes printing","festival hampers office supplies","printer ink paper stationery","cleaning supplies office pantry"],
"maintenance":["forklift service repair maintenance","spare parts packing line urgent","electrical repair safety gloves","machine service breakdown maintenance"],
"logistics":["delivery transport logistics shipment","courier parcel dispatch vehicle","warehouse transport delivery service"],
}
def tokens(text): return re.findall(r"[a-z]+", text.lower())
class NaiveBayes:
    def __init__(self):
        self.class_counts=Counter(); self.word_counts=defaultdict(Counter); self.vocab=set()
        for label,docs in TRAINING.items():
            for doc in docs:
                self.class_counts[label]+=1
                for w in tokens(doc):
                    self.word_counts[label][w]+=1; self.vocab.add(w)
    def predict(self,text):
        words=tokens(text); scores={}
        total=sum(self.class_counts.values())
        for label in TRAINING:
            score=math.log(self.class_counts[label]/total)
            denom=sum(self.word_counts[label].values())+len(self.vocab)
            for w in words:
                score+=math.log((self.word_counts[label][w]+1)/denom)
            scores[label]=score
        best=max(scores,key=scores.get)
        exps={k:math.exp(v-max(scores.values())) for k,v in scores.items()}
        confidence=round(exps[best]/sum(exps.values())*100,1)
        return {"category":best,"confidence":confidence,"scores":{k:round(v,2) for k,v in scores.items()}}
MODEL=NaiveBayes()
def predict_category(text): return MODEL.predict(text)
def duplicate_score(text, recent_texts):
    a=Counter(tokens(text))
    if not a or not recent_texts: return 0
    best=0
    for other in recent_texts:
        b=Counter(tokens(other)); common=sum((a&b).values())
        score=common/max(1,min(sum(a.values()),sum(b.values())))*100
        best=max(best,round(score,1))
    return best
def amount_anomaly(category, amount):
    ranges={"it_hardware":(3000,620000),"furniture":(8000,240000),"software":(50000,200000),"office":(3000,110000),"maintenance":(8000,350000),"logistics":(5000,200000),"general":(0,500000)}
    low,high=ranges.get(category,ranges["general"])
    return amount>high or (0<amount<low)
