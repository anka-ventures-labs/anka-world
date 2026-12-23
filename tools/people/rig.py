"""The skeleton contract every person shares, and moving meshes between poses.

All people stand in one rest pose: MHR's own neutral, arms about 45 degrees
down, metres, y up, facing +z, soles on y = 0. Bones have no rotation at rest,
so a clip holds the same rotations for everybody and only the hips' travel is
scaled by leg length. Names follow Godot's SkeletonProfileHumanoid where it
has one. MHR's 127 joints are folded into 75.
"""
import numpy as np
from scan import ROOT, normals
import scipy.sparse as sp

RIG = np.load('mhr/assets/rig.npz')
MHR_NAMES = [str(x) for x in RIG['joint_names']]
MHR_PARENT = RIG['joint_parents']
MHR_PARAMETERS = [str(x) for x in RIG['parameter_names']][:204]
ix = MHR_NAMES.index

# name, parent, MHR joint it sits on
BONES = [('Hips', '', 'root'), ('Spine0', 'Hips', 'c_spine0'), ('Spine', 'Spine0', 'c_spine1'), ('Chest', 'Spine', 'c_spine2'),
         ('UpperChest', 'Chest', 'c_spine3'), ('Neck', 'UpperChest', 'c_neck'), ('NeckTwist', 'Neck', 'c_neck_twist0_proc'),
         ('Head', 'Neck', 'c_head'), ('Jaw', 'Head', 'c_jaw'), ('LeftEye', 'Head', 'l_eye'), ('RightEye', 'Head', 'r_eye')]
for S, s in (('Left', 'l'), ('Right', 'r')):
    BONES += [(S+'Shoulder', 'UpperChest', s+'_clavicle'), (S+'UpperArm', S+'Shoulder', s+'_uparm'),
              (S+'UpperArmTwist0', S+'UpperArm', s+'_uparm_twist0_proc'), (S+'UpperArmTwist1', S+'UpperArm', s+'_uparm_twist2_proc'),
              (S+'LowerArm', S+'UpperArm', s+'_lowarm'), (S+'LowerArmTwist1', S+'LowerArm', s+'_lowarm_twist2_proc'),
              (S+'LowerArmTwist2', S+'LowerArm', s+'_lowarm_twist4_proc'), (S+'Hand', S+'LowerArm', s+'_wrist')]
    for F, f in (('Index', 'index'), ('Middle', 'middle'), ('Ring', 'ring'), ('Little', 'pinky')):
        root = S+'Hand'
        if f == 'pinky':
            BONES.append((S+'LittleMetacarpal', root, s+'_pinky0')); root = S+'LittleMetacarpal'
        for P, k in (('Proximal', '1'), ('Intermediate', '2'), ('Distal', '3')):
            BONES.append((S+F+P, root, f'{s}_{f}{k}')); root = S+F+P
    BONES += [(S+'ThumbMetacarpal', S+'Hand', s+'_thumb0'), (S+'ThumbTwist', S+'ThumbMetacarpal', s+'_thumb1'),
              (S+'ThumbProximal', S+'ThumbTwist', s+'_thumb2'), (S+'ThumbDistal', S+'ThumbProximal', s+'_thumb3')]
    BONES += [(S+'UpperLeg', 'Hips', s+'_upleg'), (S+'UpperLegTwist0', S+'UpperLeg', s+'_upleg_twist0_proc'),
              (S+'UpperLegTwist1', S+'UpperLeg', s+'_upleg_twist2_proc'), (S+'LowerLeg', S+'UpperLeg', s+'_lowleg'),
              (S+'LowerLegTwist', S+'LowerLeg', s+'_lowleg_twist4_proc'), (S+'Foot', S+'LowerLeg', s+'_foot'), (S+'Toes', S+'Foot', s+'_ball')]
NAMES = [b[0] for b in BONES]
PARENT = np.array([NAMES.index(b[1]) if b[1] else -1 for b in BONES])
ON = np.array([ix(b[2]) for b in BONES])
TIPS = {S+F: f'{s}_{f}_null' for S, s in (('Left', 'l'), ('Right', 'r')) for F, f in
        (('Index', 'index'), ('Middle', 'middle'), ('Ring', 'ring'), ('Little', 'pinky'), ('Thumb', 'thumb'))}


def folding():
    """127 joints to 75 bones: each row says which bones carry a joint's weight."""
    out = np.zeros((127, len(BONES)))
    direct = {int(j): i for i, j in enumerate(ON)}
    for j, name in enumerate(MHR_NAMES):
        if j in direct:
            out[j, direct[j]] = 1; continue
        side = {'l': 'Left', 'r': 'Right'}.get(name[0])
        split = None
        if 'uparm_twist' in name or 'upleg_twist' in name:      # 0 follows none of the twist, 4 all of it
            k = int(name.split('twist')[1][0]) / 4
            limb = side+('UpperArm' if 'arm' in name else 'UpperLeg')
            split = {limb+'Twist0': max(1-2*k, 0), limb+'Twist1': 1-abs(2*k-1), limb: max(2*k-1, 0)}
        elif 'lowarm_twist' in name or name.endswith('wrist_twist'):
            k = min(int(name.split('twist')[1][0]) / 5, .8) if 'proc' in name else .8
            split = {side+'LowerArm': max(1-k/.4, 0), side+'LowerArmTwist1': 1-abs(k/.4-1), side+'LowerArmTwist2': max(k/.4-1, 0)}
        elif 'lowleg_twist' in name:
            k = int(name.split('twist')[1][0]) / 4
            split = {side+'LowerLeg': 1-k, side+'LowerLegTwist': k}
        elif name == 'c_neck_twist1_proc':
            split = {'NeckTwist': .5, 'Neck': .5}
        if split:
            for b, w in split.items(): out[j, NAMES.index(b)] += w
        else:
            p = MHR_PARENT[j]
            while p >= 0 and p not in direct: p = MHR_PARENT[p]
            out[j, direct[p] if p >= 0 else 0] = 1
    assert np.allclose(out.sum(1), 1)
    return out


FOLD = folding()


def quat(q):
    """(n, 4) xyzw to matrices."""
    x, y, z, w = (q/np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w),
                     2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)


def moves(rest, posed):
    """Per joint 3 x 4: from the rest pose to a posed state. States are MHR's, in centimetres."""
    A, B = quat(rest[:, 3:7]), quat(posed[:, 3:7])
    s = (posed[:, 7]/rest[:, 7])[:, None, None]
    R = B @ A.transpose(0, 2, 1) * s
    t = posed[:, :3]/100 - np.einsum('jab,jb->ja', R, rest[:, :3]/100)
    return np.concatenate([R, t[..., None]], 2)


def pose(V, W, M):
    """Linear blend skinning. W is vertices by joints."""
    A = np.einsum('vj,jab->vab', W, M)
    return np.einsum('vab,vb->va', A[..., :3], V)+A[..., 3], A[..., :3]


def unpose(V, W, M):
    A = np.einsum('vj,jab->vab', W, M)
    inv = np.linalg.inv(A[..., :3])
    return np.einsum('vab,vb->va', inv, V-A[..., 3]), inv


def turn(N, A):
    """Normals by a blended matrix."""
    out = np.einsum('vba,vb->va', np.linalg.inv(A), N)
    return out/(np.linalg.norm(out, axis=1, keepdims=True)+1e-12)


def adjacency(F, n):
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    a = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr()
    return ((a+a.T) > 0).astype(float)


def weld(V, digits=6):
    """First of every group of vertices that share a place, and the map to it."""
    _, first, back = np.unique(np.round(V, digits), axis=0, return_index=True, return_inverse=True)
    return first, back.ravel()
