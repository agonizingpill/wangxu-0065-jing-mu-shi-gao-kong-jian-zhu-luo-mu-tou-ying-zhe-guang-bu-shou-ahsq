"""Density grouping of factual storm-shelter roll examples."""
from hashlib import sha256
import json

import numpy as np
from sklearn.cluster import DBSCAN
from sklearn.preprocessing import StandardScaler

from core.errors import DomainError
from domain.wrap_checks import vector


def find(roll, archive):
    if len(archive)<18:
        raise DomainError(409,"At least 18 same-material archive samples are required")
    training=[vector(row) for row in archive]
    scaling=StandardScaler().fit(training)
    design=scaling.transform(training)
    model=DBSCAN(eps=.47,min_samples=4).fit(design)
    core=model.core_sample_indices_
    values=[stamp for stamp in set(model.labels_) if int(stamp)!=-1]
    if not len(core) or len(values)<2:
        raise DomainError(409,"Archive has inadequate repeatable wrap clusters")
    query=scaling.transform([vector(roll)])[0]
    distance=np.linalg.norm(design[core]-query,axis=1)
    best=int(np.argmin(distance))
    group=int(model.labels_[core[best]]) if distance[best]<=.47 else -1
    types=[archive[index]["code"] for index,label in enumerate(model.labels_) if label==group] if group!=-1 else []
    return {"group":group,"nearest_distance":round(float(distance[best]),6),"support":types,
            "sample_count":len(archive),"cluster_count":len(values),"dry_confirmed":roll["moisture"]<=12},sha256(
                json.dumps(archive,sort_keys=True).encode()
            ).hexdigest()
