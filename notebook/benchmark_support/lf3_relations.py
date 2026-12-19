"""Adapters for the LF3 distribution's developmental and language controllers."""
from types import SimpleNamespace

import numpy as np
import observations
from developmental import ALPHA, K, Developmental, fit, partition
from multilingual import Multi
from multilingual_corpus import norm
from synpre import BipolarOS, Core, field


def educate(name, inputs, outputs, order=None):
    lab = SimpleNamespace(o=BipolarOS(), max_witnesses=0)
    x, y = np.asarray(inputs, float), np.asarray(outputs, float)
    schema = dict(left=['r']*x.shape[1], right=['r']*y.shape[1], order=order)
    table = None
    for left, right in zip(x, y, strict=True):
        observations.acquire(lab, name, schema, table, left.tolist()+right.tolist())
        table = lab.o.instructions[name]
    if table is None:
        raise ValueError("LF3 requires at least one observation")
    assert table.dyad_state['version'] == 5 and table.dyad_state['events'] == len(x)
    return table


class SequenceCore(Core):
    def choose(self, labels, loss, cost=None, weight=1.):
        # Core.choose builds an untyped @regulate instruction. Keep its exact
        # minimum-energy validation criterion, including first-index tie breaks.
        score = np.asarray(loss) + (0 if cost is None else weight*np.asarray(cost))
        self.tick('regulation')
        weights = field.reflect(-score)
        best = np.flatnonzero(weights == weights.max())
        return labels[int(best[np.argmin(score[best])])]


class LF3OS(BipolarOS):
    def __init__(self):
        super().__init__()
        self.core = SequenceCore()

    def install(self, I):
        # The bundled logic_library and Multi.table still emit plain tables.
        if I.dyad_state is None:
            if not I.name.startswith(('dev.logic.', 'multi.')) or np.any(I.cost) or np.any(I.mass != 1):
                raise ValueError(f'Unexpected untyped relation: {I.name}')
            learned = educate(I.name, I.minus, I.plus)
            if not (np.array_equal(learned.minus, I.minus) and np.array_equal(learned.plus, I.plus)):
                raise ValueError(f'Ambiguous witness mapping: {I.name}')
            learned.symbols = list(I.symbols)
            learned.provenance.update(I.provenance)
            I = learned
        return super().install(I)


class LF3Developmental(Developmental):
    def materialize(self, spec, f, s, idx, scope):
        keys, counts, prior = fit(f, s, idx)
        if not len(keys):
            raise ValueError('Empty observer')
        classes, groups = partition(counts)
        self.serial += 1
        name = f'dev.r{self.serial:05d}'
        observer = self.o.install(educate(name+'.observe', keys[:, None], classes[:, None]))
        lookup = np.array([round(self.o.execute(observer.name, minus=[int(v)], hard=True)['plus'][0])
                           for v in keys], int)
        assert np.array_equal(lookup, classes)
        # Keep the controller's smoothing and unseen-context prior. Compile the
        # conditional directly as v5 so inherited predict uses coupled.execute.
        conditional = (groups+ALPHA)/(groups.sum(1, keepdims=True)+K*ALPHA)
        self.o.install(educate(name+'.relation', keys[:, None], conditional[lookup]))
        self.records[name] = dict(spec=spec, keys=keys, classes=lookup, prior=prior,
                                  scope=scope, groups=len(groups), examples=len(idx))
        return name


class LF3Multi(Multi):
    def rank_candidates(self, text, rows):
        """Only source text supplies features. Candidate positions are witnesses."""
        if len(rows) < 2 or rows[0]['match'] != 'similar example, not translation':
            return rows
        def features(sentence):
            words = norm(sentence).split()
            return {(w,) for w in words} | set(zip(words, words[1:]))

        candidates = [features(r['source']) for r in rows]
        vocabulary = sorted(set.union(*candidates))
        if not vocabulary:
            return rows
        def vector(terms):
            return [int(term in terms) for term in vocabulary]

        relation = educate('multi.search', [vector(t) for t in candidates], np.eye(len(rows)))
        reply = self.o.core.execute(relation, minus=vector(features(text)))
        if reply.get('temperature_source') != 'acquired_psi':
            raise RuntimeError('Missing LF3 ranking')
        return [rows[i] for i in np.argsort(-np.asarray(reply['plus']), kind='stable')]

    def translate(self, src, dst, text):
        return self.rank_candidates(text, super().translate(src, dst, text))
