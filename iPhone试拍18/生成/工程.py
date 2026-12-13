from pathlib import Path
from hashlib import sha1
import plistlib,json
here=Path(__file__).resolve().parents[1]/'FrameKit'
app=here/'FrameKit'
project=here/'FrameKit.xcodeproj'
schemes=project/'xcshareddata'/'xcschemes'
schemes.mkdir(parents=True,exist_ok=True)
bundle='local.framekit.iphone14p.jb6d901f4d'
plist={
'CFBundleDevelopmentRegion':'zh_CN','CFBundleDisplayName':'取景助手','CFBundleExecutable':'$(EXECUTABLE_NAME)',
'CFBundleIdentifier':'$(PRODUCT_BUNDLE_IDENTIFIER)','CFBundleInfoDictionaryVersion':'6.0','CFBundleName':'$(PRODUCT_NAME)',
'CFBundlePackageType':'APPL','CFBundleShortVersionString':'$(MARKETING_VERSION)','CFBundleVersion':'$(CURRENT_PROJECT_VERSION)',
'LSRequiresIPhoneOS':True,'LSApplicationCategoryType':'public.app-category.photography',
'NSCameraUsageDescription':'用后置主摄拍摄当前照片组，原片先保存到本机。选择文件夹后，结束拍摄时将自动复制到该位置。',
'UIFileSharingEnabled':True,'LSSupportsOpeningDocumentsInPlace':True,
'UISupportedInterfaceOrientations':['UIInterfaceOrientationPortrait'],'UILaunchScreen':{},
'UIApplicationSceneManifest':{'UIApplicationSupportsMultipleScenes':False,'UISceneConfigurations':{}},
'UIApplicationSupportsIndirectInputEvents':True}
(app/'Info.plist').write_bytes(plistlib.dumps(plist))
uid=lambda n:sha1(('jb18::'+n).encode()).hexdigest()[:24].upper()
objs={}
def make(n,isa,**props):
 k=uid(n)
 assert k not in objs
 objs[k]=dict(isa=isa,**props)
 return k
sources=[];resources=[];children=[]
for s in sorted(app.glob('*.swift')):
 ref=make(s.name,'PBXFileReference',lastKnownFileType='sourcecode.swift',path=s.name,sourceTree='<group>')
 children.append(ref)
 sources.append(make('build'+s.name,'PBXBuildFile',fileRef=ref))
for name,typ in [('Assets.xcassets','folder.assetcatalog'),('Examples','folder'),('Info.plist','text.plist.xml')]:
 ref=make(name,'PBXFileReference',lastKnownFileType=typ,path=name,sourceTree='<group>')
 children.append(ref)
 if name!='Info.plist':resources.append(make('build'+name,'PBXBuildFile',fileRef=ref))
prod=make('product','PBXFileReference',explicitFileType='wrapper.application',includeInIndex=0,path='FrameKit.app',sourceTree='BUILT_PRODUCTS_DIR')
products=make('products','PBXGroup',children=[prod],name='Products',sourceTree='<group>')
grp=make('appfiles','PBXGroup',children=children,path='FrameKit',sourceTree='<group>')
root=make('root','PBXGroup',children=[grp,products],sourceTree='<group>')
phases=[make(k,'PBX'+k+'BuildPhase',buildActionMask=2147483647,files=refs,runOnlyForDeploymentPostprocessing=0) for k,refs in [('Sources',sources),('Frameworks',[]),('Resources',resources)]]
def configs(kind):
 allconfigs=[]
 for conf in ['Debug','Release']:
  if kind=='project':
   settings=dict(SDKROOT='iphoneos',IPHONEOS_DEPLOYMENT_TARGET='17.0',CLANG_ENABLE_MODULES='YES',CLANG_ENABLE_OBJC_ARC='YES',GCC_C_LANGUAGE_STANDARD='gnu17',SWIFT_VERSION='5.0',ENABLE_USER_SCRIPT_SANDBOXING='YES')
   if conf=='Debug':settings.update(ONLY_ACTIVE_ARCH='YES',DEBUG_INFORMATION_FORMAT='dwarf',SWIFT_ACTIVE_COMPILATION_CONDITIONS='DEBUG $(inherited)',SWIFT_OPTIMIZATION_LEVEL='-Onone',ENABLE_TESTABILITY='YES')
   else:settings.update(DEBUG_INFORMATION_FORMAT='dwarf-with-dsym',SWIFT_COMPILATION_MODE='wholemodule',SWIFT_OPTIMIZATION_LEVEL='-O',VALIDATE_PRODUCT='YES')
  else:
   settings=dict(PRODUCT_NAME='$(TARGET_NAME)',PRODUCT_BUNDLE_IDENTIFIER=bundle,SWIFT_VERSION='5.0',
   TARGETED_DEVICE_FAMILY='1',SUPPORTED_PLATFORMS='iphoneos iphonesimulator',SUPPORTS_MACCATALYST='NO',SUPPORTS_MAC_DESIGNED_FOR_IPHONE_IPAD='NO',
   ASSETCATALOG_COMPILER_APPICON_NAME='AppIcon',CODE_SIGN_STYLE='Automatic',INFOPLIST_FILE='FrameKit/Info.plist',
   GENERATE_INFOPLIST_FILE='NO',MARKETING_VERSION='0.1',CURRENT_PROJECT_VERSION='18',
   LD_RUNPATH_SEARCH_PATHS=['$(inherited)','@executable_path/Frameworks'],SWIFT_STRICT_CONCURRENCY='minimal',ENABLE_PREVIEWS='YES')
  allconfigs.append(make(kind+conf,'XCBuildConfiguration',buildSettings=settings,name=conf))
 return make(kind+'configuration','XCConfigurationList',buildConfigurations=allconfigs,defaultConfigurationIsVisible=0,defaultConfigurationName='Release')
target=make('target','PBXNativeTarget',buildConfigurationList=configs('target'),buildPhases=phases,buildRules=[],dependencies=[],name='FrameKit',productName='FrameKit',productReference=prod,productType='com.apple.product-type.application')
projectId=make('project','PBXProject',attributes={'BuildIndependentTargetsInParallel':'YES','LastSwiftUpdateCheck':'1600','LastUpgradeCheck':'1600','TargetAttributes':{target:{'CreatedOnToolsVersion':'16.0','ProvisioningStyle':'Automatic'}}},buildConfigurationList=configs('project'),compatibilityVersion='Xcode 14.0',developmentRegion='zh-Hans',hasScannedForEncodings=0,knownRegions=['zh-Hans','en','Base'],mainGroup=root,productRefGroup=products,projectDirPath='',projectRoot='',targets=[target])
def encode(obj,level=0):
 tab='\t'*level
 if isinstance(obj,dict):return '{\n'+''.join(tab+'\t'+k+' = '+encode(v,level+1)+';\n' for k,v in obj.items())+tab+'}'
 if isinstance(obj,list):return '('+''.join(encode(v,level+1)+', ' for v in obj)+')'
 if isinstance(obj,int):return str(obj)
 if obj in objs or obj.isalnum():return obj
 return json.dumps(obj,ensure_ascii=False)
data=dict(archiveVersion=1,classes={},objectVersion=56,objects=objs,rootObject=projectId)
(project/'project.pbxproj').write_text('// !$*UTF8*$!\n'+encode(data)+'\n',encoding='utf8',newline='\n')
ref=f'<BuildableReference BuildableIdentifier="primary" BlueprintIdentifier="{target}" BuildableName="FrameKit.app" BlueprintName="FrameKit" ReferencedContainer="container:FrameKit.xcodeproj"/>'
(schemes/'FrameKit.xcscheme').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<Scheme LastUpgradeVersion="1600" version="1.7">
  <BuildAction parallelizeBuildables="YES" buildImplicitDependencies="YES">
    <BuildActionEntries>
      <BuildActionEntry buildForTesting="YES" buildForRunning="YES" buildForProfiling="YES" buildForArchiving="YES" buildForAnalyzing="YES">
        {ref}
      </BuildActionEntry>
    </BuildActionEntries>
  </BuildAction>
  <TestAction buildConfiguration="Debug" selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB" selectedLauncherIdentifier="Xcode.DebuggerFoundation.Launcher.LLDB" shouldUseLaunchSchemeArgsEnv="YES"><Testables/></TestAction>
  <LaunchAction buildConfiguration="Debug" selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB" selectedLauncherIdentifier="Xcode.DebuggerFoundation.Launcher.LLDB" launchStyle="0" useCustomWorkingDirectory="NO" ignoresPersistentStateOnLaunch="NO" debugDocumentVersioning="YES" debugServiceExtension="internal" allowLocationSimulation="NO">
    <BuildableProductRunnable runnableDebuggingMode="0">{ref}</BuildableProductRunnable>
  </LaunchAction>
  <ProfileAction buildConfiguration="Release" shouldUseLaunchSchemeArgsEnv="YES" savedToolIdentifier="" useCustomWorkingDirectory="NO" debugDocumentVersioning="YES">
    <BuildableProductRunnable runnableDebuggingMode="0">{ref}</BuildableProductRunnable>
  </ProfileAction>
  <AnalyzeAction buildConfiguration="Debug"/>
  <ArchiveAction buildConfiguration="Release" revealArchiveInOrganizer="YES"/>
</Scheme>
''',encoding='utf8',newline='\n')
print('Project',target,len(sources),'sources',len(resources),'resources')

