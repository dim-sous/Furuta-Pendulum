from plant import rod
import model
import config

def test_rod():
    d, I = rod(3,2)
    assert d == 1
    assert I == 1 

def test_rod_matches_the_key():
    m_arm = config.PLANT["m_arm"]
    l_arm = config.PLANT["l_arm"]
    m_pen = config.PLANT["m_pend"]
    l_pen = config.PLANT["l_pend"]
    assert rod(m_arm, l_arm) == model.rod(m_arm, l_arm)
    assert rod(m_pen, l_pen) == model.rod(m_pen, l_pen)