"""Generate a looping synthetic gait and write one settled cycle."""
import csv
import math
from hippy_motion import HipModel, drive_from_poses


def gait(t):
    c, s = math.cos(0.12*math.sin(t)), math.sin(0.12*math.sin(t))
    return (0.035*math.sin(t), 0.025*math.cos(2*t), 0), ((c,0,s),(0,1,0),(-s,0,c))


if __name__ == "__main__":
    fps = 60
    pos, rot = zip(*(gait(math.tau*i/fps) for i in range(fps)))
    cycle = drive_from_poses(pos, rot, fps, loop=True)
    with open("gait.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["frame","side","point","dx_m","dy_m","dz_m"])
        for side in ("L", "R"):
            model = HipModel(side, adult=True)
            for d in cycle*2:
                model.step(1/fps, d)
            for frame, d in enumerate(cycle):
                for key, delta in model.step(1/fps, d).items():
                    writer.writerow([frame, side, key, *delta])
