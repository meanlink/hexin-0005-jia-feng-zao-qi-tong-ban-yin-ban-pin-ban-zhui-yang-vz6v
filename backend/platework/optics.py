"""Density cluster registration signatures in units of physical tolerances."""
import numpy as np
from sklearn.cluster import OPTICS

from platework.models import FEATURES, MAX_REACH, MIN_SAMPLES, SCALES


def group_signatures(samples):
    values = np.asarray([[sample[feature] for feature in FEATURES] for sample in samples])
    classifier = OPTICS(
        min_samples=MIN_SAMPLES, min_cluster_size=MIN_SAMPLES, max_eps=MAX_REACH,
        cluster_method="xi", xi=0.05,
    ).fit(values / np.asarray(SCALES))
    return [
        {
            "sample_code": samples[index]["code"],
            "label": int(classifier.labels_[index]),
            "reach": round(float(classifier.reachability_[index]), 6) if np.isfinite(classifier.reachability_[index]) else None,
            "order_index": order,
        }
        for order, index in enumerate(classifier.ordering_)
    ]
