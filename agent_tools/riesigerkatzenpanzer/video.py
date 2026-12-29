"""Join preview frames to mp4. blender --factory-startup -b -P video.py -- WORK"""
import bpy,sys,glob,os
a=sys.argv[sys.argv.index('--')+1:];a[0]=__import__('os').path.abspath(a[0]).replace('\\','/');S=a[0]
for k,out,rep in(('attack_wide','riesiger_attack_3.mp4',1),('attack_close','riesiger_shot_close_3.mp4',1)):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;fs=sorted(os.path.basename(p) for p in glob.glob(f'{S}/f/{k}_*.jpg'))*rep;sc.sequence_editor_create()
    st=sc.sequence_editor.sequences.new_image('s',f'{S}/f/{fs[0]}',1,1)
    for f in fs[1:]: st.elements.append(f)
    st.frame_final_duration=len(fs);sc.frame_start,sc.frame_end=1,len(fs);r=sc.render;r.fps=20;r.resolution_x,r.resolution_y=960,540;sc.view_settings.view_transform='Standard'
    r.image_settings.file_format='FFMPEG';r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='HIGH';r.filepath=f'{S}/{out}';bpy.ops.render.render(animation=True);print('VIDEO',out,len(fs))
