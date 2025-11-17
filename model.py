# model.py
import numpy as np
from sklearn.tree import DecisionTreeRegressor

_model = None

def train_model_if_needed():
    global _model
    if _model is None:
        # tiny synthetic dataset: hours, num_subjects, energy_level -> productivity_score (0-100)
        X = np.array([
            [1,1,0],
            [2,2,1],
            [3,2,1],
            [4,3,2],
            [5,3,2],
            [6,4,2],
            [2,1,0],
            [8,4,2]
        ])
        y = np.array([30,45,50,65,70,80,40,90])
        m = DecisionTreeRegressor(max_depth=3, random_state=1)
        m.fit(X,y)
        _model = m
    return _model

def predict_productivity_score(avail_hours, num_subjects, energy):
    m = train_model_if_needed()
    emap = {'Low':0,'Medium':1,'High':2}
    X = np.array([[avail_hours, num_subjects, emap.get(energy,1)]])
    score = int(m.predict(X)[0])
    # clamp
    if score < 20: score = 20
    if score > 100: score = 100
    return score
