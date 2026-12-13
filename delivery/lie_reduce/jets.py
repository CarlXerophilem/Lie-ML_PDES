from itertools import product
import re
import sympy as sp


class JetSpace:
    """Symmetric multi-index jets, with vector dependent variables from the outset."""

    def __init__(self, independent, dependent, order):
        self.independent, self.dependent = tuple(independent), tuple(dependent)
        self.order = order
        self.zero = (0,) * len(independent)
        self.indices = sorted(
            (j for j in product(range(order + 1), repeat=len(independent)) if sum(j) <= order),
            key=lambda j: (sum(j), tuple(-v for v in j)),
        )
        self.jets = {
            (a, j): (u if not any(j) else sp.Symbol(str(u) + '_' + '_'.join(map(str, j)), real=True))
            for a, u in enumerate(dependent)
            for j in self.indices
        }

        # Reserve jet notation even beyond the prolonged order and for symbols
        # with different assumptions. This includes the h_x aliases in bed.py.
        names = '|'.join(map(re.escape, map(str, self.dependent)))
        axes = '|'.join(map(re.escape, map(str, self.independent)))
        self.jet_name = re.compile(rf'(?:{names})_(?:\d+(?:_\d+)*|(?:{axes})+)')

    def jet(self, a, *j):
        return self.jets[a, tuple(j)]

    def D(self, expression, axis):
        """Apply a total derivative, raising if a required jet is unavailable."""
        expression = sp.sympify(expression)
        result = sp.diff(expression, self.independent[axis])
        for (a, j), v in self.jets.items():
            derivative = sp.diff(expression, v)
            if derivative == 0:
                continue
            nxt = tuple(n + int(k == axis) for k, n in enumerate(j))
            if (a, nxt) not in self.jets:
                raise ValueError('total derivative exceeds allocated jet order')
            result += derivative * self.jets[a, nxt]
        return sp.expand(result)

    def contains_derivatives(self, field):
        """Reject dependence on any registered jet, including symbols with altered assumptions."""
        for value in field:
            expr = sp.sympify(value)
            if expr.has(sp.Derivative) or any(
                self.jet_name.fullmatch(v.name) for v in expr.atoms(sp.Symbol)
            ):
                return True
        return False

    def prolong(self, field):
        """Prolong one point field once for all equations in a system."""
        if self.contains_derivatives(field):
            raise ValueError('point generators cannot contain jets or unevaluated derivatives')
        n = len(self.independent)
        xi, eta = tuple(field[:n]), tuple(field[n:])
        if len(eta) != len(self.dependent):
            raise ValueError('generator has wrong vector dimension')
        dxi = [[self.D(v, i) for v in xi] for i in range(n)]
        result = {}
        for a, e in enumerate(eta):
            result[a, self.zero] = sp.sympify(e)
            for j in self.indices[1:]:
                i = next(k for k, v in enumerate(j) if v)
                prev = tuple(v - int(k == i) for k, v in enumerate(j))
                result[a, j] = sp.expand(
                    self.D(result[a, prev], i)
                    - sum(
                        self.jets[a, tuple(v + int(k == l) for k, v in enumerate(prev))] * dxi[i][l]
                        for l in range(n)
                    )
                )
        return result

    def act(self, expression, field):
        """Apply the prolonged point field to a single residual."""
        return self.act_on_system((expression,), field)[0]

    def act_on_system(self, equations, field):
        """Reuse the same prolonged coefficients across all balance laws."""
        coefficients = self.prolong(field)
        directions = dict(zip(self.independent, field))
        directions.update((v, coefficients[key]) for key, v in self.jets.items())
        results = []
        for eq in map(sp.sympify, equations):
            symbols = eq.free_symbols
            action = sum(weight * sp.diff(eq, x) for x, weight in directions.items() if x in symbols)
            results.append(sp.expand(action))
        return tuple(results)

    def pullback(self, graphs):
        return {
            v: (
                sp.diff(graphs[a], *[(x, k) for x, k in zip(self.independent, j) if k])
                if any(j)
                else graphs[a]
            )
            for (a, j), v in self.jets.items()
        }
