def rod(m: float, l: float) -> tuple[float, float]:
    """Distance from the pivot to the center of mass & moment of inertia about the center of mass, for an axis perpendicular to the rod.

    Parameters
    ----------
    m : float
        Mass, in kg
    l : float
        Length in m

    Returns
    ---------
    d : float
        Distance, in m
    I : float
        Moment of Inertia, in kg * m^2
    """
    d = l / 2
    I = m * l**2 / 12
    return d, I