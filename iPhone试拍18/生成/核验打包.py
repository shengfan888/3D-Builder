from pathlib import Path, PurePosixPath
import hashlib, sys, os, json, zipfile, plistlib, subprocess, shutil, xml.etree.ElementTree as XML, uuid, struct
root = Path(__file__).resolve().parents[1]
src = root/'FrameKit'
results = root/'检查'
export = root/'交付'
export.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'工作'/'python'))
import tree_sitter,tree_sitter_swift,openstep_parser
compiler=root/'work/swiftbin/swift-frontend.exe'
swiftbin=compiler if compiler.exists() else 'swiftc'
parse=tree_sitter.Parser(tree_sitter.Language(tree_sitter_swift.language()))
def compiler_run(params):
    return subprocess.run([str(swiftbin),*params],capture_output=True,text=True,check=True)
def check(codebase):
    proj = codebase/'FrameKit.xcodeproj'
    code = codebase/'FrameKit'
    ref = openstep_parser.OpenStepDecoder.ParseFromString((proj/'project.pbxproj').read_text(encoding='utf-8'))
    records=ref['objects']
    project = records[ref['rootObject']]
    assert len(project['targets'])==1
    tid=project['targets'][0]; target=records[tid]
    assert target['name']=='FrameKit'
    def settings(node):
        return [records[x]['buildSettings'] for x in records[node['buildConfigurationList']]['buildConfigurations']]
    for s in settings(project):
        assert s['IPHONEOS_DEPLOYMENT_TARGET']=='17.0'
    for s in settings(target):
        assert s['CODE_SIGN_STYLE']=='Automatic' and not s.get('DEVELOPMENT_TEAM')
        assert (codebase/s['INFOPLIST_FILE']).exists()
    phase={records[x]['isa']:records[x] for x in target['buildPhases']}
    assert set(phase)=={'PBXSourcesBuildPhase','PBXResourcesBuildPhase','PBXFrameworksBuildPhase'}
    def files(k):
        return {records[records[x]['fileRef']]['path'] for x in phase[k]['files']}
    assert files('PBXFrameworksBuildPhase')==set()
    assert files('PBXResourcesBuildPhase')=={'Assets.xcassets','Examples'}
    sources=sorted(code.glob('*.swift'))
    assert files('PBXSourcesBuildPhase')=={f.name for f in sources}
    scheme=XML.parse(proj/'xcshareddata/xcschemes/FrameKit.xcscheme')
    assert [b.get('BlueprintIdentifier') for b in scheme.iter('BuildableReference')]==[tid]*3
    info=plistlib.loads((code/'Info.plist').read_bytes())
    assert info['UIFileSharingEnabled'] and info['LSSupportsOpeningDocumentsInPlace']
    assert [x for x in info if 'UsageDescription' in x]==['NSCameraUsageDescription']
    icon=code/'Assets.xcassets/AppIcon.appiconset'
    pixel=(icon/json.loads((icon/'Contents.json').read_text())['images'][0]['filename']).read_bytes()
    assert struct.unpack('>II',pixel[16:24])==(1024,1024) and pixel[25]==2
    examples=code/'Examples'
    for name,length in [('arch',6),('line',6),('space',6),('near',4)]:
        for i in range(length):
            base=examples/f'{name}{i}'
            assert base.with_suffix('.jpg').read_bytes().startswith(b'\xff\xd8')
            assert base.with_name(base.name+'-map.png').read_bytes().startswith(b'\x89PNG')
    assert len(list(examples.iterdir()))==44
    tests=[codebase/'Check/PhotoTest.swift']
    for file in [*sources,*tests]:
        assert not parse.parse(file.read_bytes()).root_node.has_error,file
    flags=['-parse','-swift-version','5']
    if not compiler.exists():flags=['-frontend']+flags
    for batch in [sources,tests]:compiler_run(flags+[str(f) for f in batch])
    alltext='\n'.join(f.read_text(encoding='utf8') for f in sources)
    for string in ('fileDataRepresentation()','SHA256.hash','maxPhotoDimensions','AVCaptureVideoPreviewLayer','startAccessingSecurityScopedResource','minimalBookmark','Disk.verify(file, frame)','NSFileCoordinator','case open, local, queued, sent, blocked'):
        assert string in alltext,string
    for string in ('URLSession','AVCaptureVideoDataOutput','jpegData(','pngData(','AVMediaType.audio','PHPhotoLibrary','http://','https://','UIGraphicsImageRenderer','UIImageWriteToSavedPhotosAlbum'):
        assert string not in alltext,string
    return dict(sources=[f.name for f in sources],scheme=tid,thirdPartyLibraries=0,examplePhotos=22,maps=22,appIcon='1024x1024 RGB',swiftParse=True,treeParse=True,signing='Automatic, team not set',minimumIOS='17.0')
checks=check(src)
checks['compiler']=compiler_run(['-version']).stdout.strip()
checks['limitations']=['No Apple SDK on Windows','No Xcode build, signing, device camera or external provider test on this host','PhotoTest.swift packaged for the Mac, not executed here']
meta=results/'安装页.json'
if meta.is_file() and json.loads(meta.read_text('utf8')).get('errors') is not None:
    checks['htmlStaticErrors']=json.loads(meta.read_text('utf8'))['errors']
    assert checks['htmlStaticErrors']==0
assert not json.loads((results/'Mac核对页测试.json').read_text('utf8'))['issues']
bundle=export/'FrameKit18-iPhone测试版.zip'
files=sorted(f for f in src.rglob('*') if f.is_file() and f.name!='.DS_Store' and 'xcuserdata' not in f.parts)
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for path in files:
        key='FrameKit/'+path.relative_to(src).as_posix()
        assert not any(x in key for x in ['.mobileprovision','.p12','.key','work/','swiftbin','__MACOSX'])
        z.write(path,key)
folder=results/('解压验证-'+uuid.uuid4().hex[:8])
with zipfile.ZipFile(bundle) as z:
    assert len(z.namelist())==len(set(z.namelist()))==len(files)
    assert z.testzip() is None
    for path in z.namelist():assert not PurePosixPath(path).is_absolute() and '..' not in PurePosixPath(path).parts
    z.extractall(folder)
for file in files:assert file.read_bytes()==(folder/file.relative_to(root)).read_bytes()
check(folder/'FrameKit')
checks.update(files=len(files),size=bundle.stat().st_size,zip=hashlib.sha256(bundle.read_bytes()).hexdigest())
bundle.with_suffix('.sha256').write_text(checks['zip']+'  '+bundle.name+'\n',encoding='utf-8')
(results/'工程与交付检查.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(checks,ensure_ascii=False))
print(folder)

