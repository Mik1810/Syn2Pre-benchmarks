"""Constitutive plasticity of both actual fields.
Phi reinforces an identification; psi changes the contrast of a distinction.
Neither law knows the identity, dimension, or storage layout of its field.
"""

def phi(mass, identification=1.):
    """Accumulate the mass of an experienced identification."""
    return mass + identification


def psi(contrast, distinction, discrepancy, mass):
    """Evolve contrast; zero distinction or discrepancy gives zero update.
    Arrays broadcast over connections; no field-specific learning rate.
    """
    sensitivity = 1. - 1. / (1. + distinction)
    return contrast + discrepancy / (1. + mass) * sensitivity


def log_precision(contrast):
    """Dependent coefficient; never retained in acquired state."""
    return -.5 * contrast
