from pathlib import Path
import shutil,os,torch
from ultralytics import YOLO
out=Path(__file__).resolve().parent
folder=out/'models'
folder.mkdir(exist_ok=True)
os.chdir(folder)
torch.set_num_threads(2)
for size in (320,416,480,640):
 p=folder/f'pose{size}.pt'
 if (folder/f'pose{size}_ncnn_model/metadata.yaml').exists():continue
 shutil.copyfile(out.parent/'routine_notebooks/yolo11n-pose.pt',p)
 print(YOLO(str(p)).export(format='ncnn',imgsz=size,device='cpu',half=False))
