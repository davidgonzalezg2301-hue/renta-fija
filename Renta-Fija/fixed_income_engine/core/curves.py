import numpy as np
from scipy.optimize import minimize

class NelsonSiegelSvensson:
    def __init__(self, beta0=0.04, beta1=-0.01, beta2=0.01, beta3=0.01, tau1=1.5, tau2=5.0):
        self.params = np.array([beta0, beta1, beta2, beta3, tau1, tau2], dtype=float)

    @staticmethod
    def rate(t, b0, b1, b2, b3, t1, t2):
        t = np.maximum(np.asarray(t, dtype=float), 1e-6)
        t1, t2 = max(float(t1), 1e-4), max(float(t2), 1e-4)
        f1 = (1.0 - np.exp(-t / t1)) / (t / t1)
        f2 = f1 - np.exp(-t / t1)
        f3 = ((1.0 - np.exp(-t / t2)) / (t / t2)) - np.exp(-t / t2)
        return b0 + b1 * f1 + b2 * f2 + b3 * f3

    def fit(self, maturities, observed_yields):
        maturities = np.asarray(maturities, dtype=float)
        observed_yields = np.asarray(observed_yields, dtype=float)
        self.params[0] = observed_yields[-1]
        self.params[1] = observed_yields[0] - observed_yields[-1]

        def objective(p):
            b0, b1, b2, b3, t1, t2 = p
            if t1 <= 0.05 or t2 <= 0.05:
                return 1e6
            fitted = self.rate(maturities, b0, b1, b2, b3, t1, t2)
            return np.sum((fitted - observed_yields) ** 2)

        bounds = [(-0.05, 0.35), (-0.35, 0.35), (-0.35, 0.35), (-0.35, 0.35), (0.1, 30.0), (0.1, 30.0)]
        res = minimize(objective, self.params, method="L-BFGS-B", bounds=bounds)
        if res.success or res.fun < 1e-2:
            self.params = res.x
        return res

    def get_spot_curve(self, t_grid):
        return self.rate(t_grid, *self.params)

    def get_forward_curve(self, t_grid, dt=1e-4):
        t_grid = np.maximum(np.asarray(t_grid, dtype=float), 1e-6)
        y1 = self.rate(t_grid, *self.params)
        y2 = self.rate(t_grid + dt, *self.params)
        return y1 + t_grid * ((y2 - y1) / dt)

    def rmse_bps(self, maturities, observed_yields):
        fitted = self.get_spot_curve(maturities)
        return float(np.sqrt(np.mean((fitted - observed_yields) ** 2)) * 10000.0)
