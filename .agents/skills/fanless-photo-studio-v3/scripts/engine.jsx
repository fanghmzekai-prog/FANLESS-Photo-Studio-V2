// The caller injects one JSON literal q. Only new files under q.out are written.
(function(q){
var old=app.displayDialogs,units=app.preferences.rulerUnits,prior=app.documents.length?app.activeDocument:null;
var c=charIDToTypeID,s=stringIDToTypeID,AD=ActionDescriptor,AR=ActionReference,AL=ActionList,N=DialogModes.NO;
var d=null,log=[],source=new File(q.file),out=q.out+"/",profile="sRGB IEC61966-2.1";
function write(file,value,binary){
    var f=new File(out+file); f.encoding=binary?"BINARY":"UTF-8";
    if(!f.open("w"))throw Error("write "+file);
    try{f.write(value)}finally{f.close()}
}
function state(str){log.push(str);write("host.txt",log.join("\n"))}
function px(x){return UnitValue(x,"px")}
function W(){return d.width.as("px")}
function H(){return d.height.as("px")}
function inspectLayer(){
    var r=new AR();r.putEnumerated(s("layer"),s("ordinal"),s("targetEnum"));return executeActionGet(r)
}
function filters(desc){
    if(!desc.hasKey(s("smartObject")))return null;
    var obj=desc.getObjectValue(s("smartObject"));
    return obj.hasKey(s("filterFX"))?obj.getList(s("filterFX")):null
}
function audit(doc){
    var rows=[app.version,doc.width.as("px"),doc.height.as("px"),String(doc.bitsPerChannel),doc.colorProfileName,doc.layers.length];
    state("DOC\t"+rows.join("\t"));
    for(var i=0;i<doc.layers.length;i++){
        var a=doc.layers[i],r=new AR();r.putIdentifier(s("layer"),a.id);
        var z=executeActionGet(r),fx=filters(z),desc=[];
        if(fx)for(var k=0;k<fx.count;k++){
            var v=fx.getObjectValue(k);
            if(v.hasKey(s("filter")))desc.push(typeIDToStringID(v.getObjectType(s("filter"))));
            else desc.push("filterFX")
        }
        state("LAYER\t"+[a.name,String(a.kind),a.opacity,a.visible,z.hasKey(s('hasUserMask'))&&z.getBoolean(s('hasUserMask')),desc.join(",")].join("\t"))
    }
}
function start(){
    if(!source.exists)throw Error("missing input");
    for(var i=0;i<app.documents.length;i++){
        var same=false;try{same=app.documents[i].fullName.fsName.toLowerCase()==source.fsName.toLowerCase()}catch(e){}
        if(same)throw Error("input already open, copy first");
    }
    if(q.raw){
        var a=new CameraRAWOpenOptions();
        a.bitsPerChannel=BitsPerChannelType.SIXTEEN;a.colorSpace=ColorSpaceType.ADOBERGB;
        a.settings=q.xmp?CameraRAWSettingsType.SELECTEDIMAGE:CameraRAWSettingsType.CAMERA;
        if(!q.xmp)a.whiteBalance=WhiteBalanceType.ASSHOT;
        if(q.acr)for(var name in q.acr)a[name]=q.acr[name];
        d=app.open(source,a);
    }else d=app.open(source);
    state("OPEN\t"+d.name+"\t"+d.bitsPerChannel+"\t"+d.mode);
    if(d.bitsPerChannel==BitsPerChannelType.THIRTYTWO)throw Error("32-bit requires a dedicated HDR workflow");
    if(d.mode!=DocumentMode.RGB)d.changeMode(ChangeMode.RGB);
    if(/NONE/i.test(String(d.colorProfileType))){
        if(!q.assume)throw Error("untagged source requires --assume-srgb or a manually assigned working copy");
        d.colorProfileName=profile;state("ASSUMED sRGB");
    }
    if(d.bitsPerChannel!=BitsPerChannelType.SIXTEEN)d.bitsPerChannel=BitsPerChannelType.SIXTEEN;
    if(q.source&&d.layers.length==1)d.activeLayer.name=q.raw?"原始显影 · Camera Raw":"原始图像 · 保留";
    if(q.max && Math.max(W(),H())>q.max)d.resizeImage(W()>=H()?px(q.max):undefined,H()>W()?px(q.max):undefined,undefined,ResampleMethod.BICUBIC);
    d.activeLayer=d.layers[0];
}
function selectRegion(path){
    var doc=app.open(new File(path)), temp;
    try{
        if(doc.width.as("px")!=W()||doc.height.as("px")!=H())throw Error("mask dimensions");
        doc.bitsPerChannel=BitsPerChannelType.SIXTEEN;
        doc.channels[0].duplicate(d);
        temp=d.channels[d.channels.length-1];
    }finally{doc.close(SaveOptions.DONOTSAVECHANGES);app.activeDocument=d}
    try{d.selection.load(temp,SelectionType.REPLACE)}finally{temp.remove();d.activeChannels=d.componentChannels}
}
function mergedLayer(){
    if(d.layers.length==1)d.activeLayer=d.activeLayer.duplicate();
    else{var st=new AD();st.putBoolean(c("Dplc"),true);executeAction(c("MrgV"),st,N)}
    return d.activeLayer
}
function frequency(o){
    var low=mergedLayer(),hi=low.duplicate();
    low.name=o.name+" · 低频色调";hi.name=o.name+" · 高频细节";
    d.activeLayer=low;low.applyGaussianBlur(o.radius);
    d.activeLayer=hi;
    // 16-bit High = (Original + inverted Low) / 2, composited in Linear Light.
    var a=new AD(),cal=new AD(),ref=new AR();
    ref.putEnumerated(c("Chnl"),c("Chnl"),c("RGB "));
    ref.putIdentifier(c("Lyr "),low.id);
    cal.putReference(c("T   "),ref);
    cal.putBoolean(c("Invr"),true);
    cal.putEnumerated(c("Clcl"),c("Clcn"),c("Add "));
    cal.putDouble(c("Scl "),2);cal.putInteger(c("Ofst"),0);
    a.putObject(c("With"),c("Clcl"),cal);
    executeAction(c("AppI"),a,N);
    hi.blendMode=BlendMode.LINEARLIGHT;
    if(o.smooth){
        d.activeLayer=low;
        var tone=low.duplicate();d.activeLayer=tone;tone.name=o.name+" · 过渡修匀";
        tone.applyGaussianBlur(o.radius*1.8);
        pick(o.mask);
        var r=new AR(),mk=new AD();mk.putClass(c('Nw  '),c('Chnl'));r.putEnumerated(c('Chnl'),c('Chnl'),c('Msk '));
        mk.putReference(c("At  "),r);mk.putEnumerated(c("Usng"),c("UsrM"),c("RvlS"));executeAction(c("Mk  "),mk,N);
        if(!inspectLayer().getBoolean(s("hasUserMask")))throw Error("missing tone mask");
        tone.opacity=o.smooth;
    }
    d.activeLayer=hi;
    d.selection.deselect();d.activeChannels=d.componentChannels;
}
function patchSpot(o){
    var work=mergedLayer();
    pick({ellipse:[o.from[0],o.from[1],o.radius/W(),o.radius/H()],feather:o.radius*.35/Math.min(W(),H())});
    executeAction(c("CpTL"),undefined,N);
    var piece=d.activeLayer;
    piece.translate(px((o.to[0]-o.from[0])*W()),px((o.to[1]-o.from[1])*H()));
    work.remove();d.activeLayer=piece
}
function pick(m){
    d.selection.deselect();
    if(!m)return;
    if(m.regionFile)selectRegion(m.regionFile);
    else if(m.luma){
        var r=new AR(),a=new AD(),t=new AR();
        r.putProperty(c("Chnl"),c("fsel"));a.putReference(c("null"),r);
        t.putEnumerated(c("Chnl"),c("Chnl"),c("RGB "));a.putReference(c("T   "),t);executeAction(c("setd"),a,N);
    }else{
        var points=[],i,p;
        if(m.ellipse)for(i=0;i<64;i++){
            p=m.ellipse;var t0=i*Math.PI/32;
            points.push([(p[0]+Math.cos(t0)*p[2])*W(),(p[1]+Math.sin(t0)*p[3])*H()])
        }
        else for(i=0;i<m.poly.length;i++)points.push([m.poly[i][0]*W(),m.poly[i][1]*H()]);
        d.selection.select(points,SelectionType.REPLACE,0,true)
    }
    if(m.feather)d.selection.feather(Math.min(950,Math.max(.5,m.feather*Math.min(W(),H()))));
    if(m.invert)d.selection.invert()
}
function make(type,v){
    var mk=new AD(),r=new AR(),a=new AD();
    r.putClass(c('AdjL'));mk.putReference(c('null'),r);a.putObject(c('Type'),type,v);
    mk.putObject(c('Usng'),c('AdjL'),a);executeAction(c('Mk  '),mk,N)
}
function curves(ch){
    var v=new AD(),ls=new AL(),names={rgb:'Cmps',r:'Rd  ',g:'Grn ',b:'Bl  '};
    for(var i in ch){
        var a=new AD(),r=new AR(),pt=new AL(),arr=ch[i];
        r.putEnumerated(c('Chnl'),c('Chnl'),c(names[i]));a.putReference(c('Chnl'),r);
        for(var j=0;j<arr.length;j+=2){
            var p=new AD();p.putDouble(c('Hrzn'),arr[j]);p.putDouble(c('Vrtc'),arr[j+1]);pt.putObject(c('Pnt '),p)
        }
        a.putList(c('Crv '),pt);ls.putObject(c('CrvA'),a)
    }
    v.putList(c('Adjs'),ls);make(c('Crvs'),v)
}
function filter(o,i){
    var stamp=new AD();stamp.putBoolean(c("Dplc"),true);
    if(d.layers.length==1)d.activeLayer=d.activeLayer.duplicate();
    else executeAction(c("MrgV"),stamp,N);
    var before=d.layers.length;
    if(!o.raster)executeAction(s('newPlacedLayer'),undefined,N);
    d.activeLayer.name=o.name;
    if(o.kind=="blur")d.activeLayer.applyGaussianBlur(o.radius);
    else if(o.kind=="usm")d.activeLayer.applyUnSharpMask(o.amount,o.radius,o.threshold);
    else{
        var desc=new AD();
        if(o.descriptor){
            var bin=new File(o.descriptor);bin.encoding="BINARY";if(!bin.open("r"))throw Error("missing preset");
            desc.fromStream(bin.read());bin.close()
        }
        state("WAIT_NIK\t"+o.plugin+"\t"+o.event);
        var result=executeAction(s(o.event),desc,o.ui?DialogModes.ALL:N);
        state("RETURN_NIK\t"+d.activeHistoryState.name);
        if(!o.raster){
            var fx=filters(inspectLayer());if(!fx||!fx.count)throw Error("smart filter not returned");
            var v=fx.getObjectValue(fx.count-1);
            if(v.hasKey(s("filter"))){
                var id=typeIDToStringID(v.getObjectType(s("filter")));
                if(id!=o.event)throw Error("unexpected filter "+id);
                result=v.getObjectValue(s("filter"))
            }
        }
        if(result&&result.count)write("nik-"+i+".bin",result.toStream(),true);
        state("NIK\t"+o.plugin+"\t"+(o.raster?"pixel":"smart")+"\t"+before+" -> "+d.layers.length)
    }
    if(o.mask){
        pick(o.mask);
        var r=new AR(),mk=new AD();mk.putClass(c('Nw  '),c('Chnl'));r.putEnumerated(c('Chnl'),c('Chnl'),c('Msk '));
        mk.putReference(c("At  "),r);mk.putEnumerated(c("Usng"),c("UsrM"),c("RvlS"));executeAction(c("Mk  "),mk,N)
    }
}
function act(o,i){
    d.selection.deselect();d.activeChannels=d.componentChannels;
    var a=new AD(),v=new AD(),ls=new AL(),k=o.kind;
    if(k=="frequency"){frequency(o);return}
    if(k=="crop"){var p=o.box;d.crop([px(p[0]*W()),px(p[1]*H()),px(p[2]*W()),px(p[3]*H())]);return}
    if(k=="rotate"){d.rotateCanvas(o.degrees);return}
    if(k=="spot")patchSpot(o);
    else if(k=="nik"||k=="blur"||k=="usm")filter(o,i);
    else{
        pick(o.mask);
        if(k=="curves")curves(o.channels);
        else if(k=="hue"){
            a.putInteger(c('H   '),o.hue||0);a.putInteger(c('Strt'),o.saturation||0);a.putInteger(c('Lght'),o.lightness||0);
            ls.putObject(c('Hst2'),a);v.putList(c('Adjs'),ls);make(c('HStr'),v)
        }else if(k=="vibrance"){v.putInteger(s('vibrance'),o.amount);v.putInteger(s('saturation'),o.saturation||0);make(s('vibrance'),v)}
        else if(k=="bw"){
            var colors=["red","yellow","green","cyan","blue","magenta"];
            for(var b=0;b<6;b++)v.putInteger(s(colors[b]),o.mix[b]);
            v.putBoolean(s('useTint'),false);make(s("blackAndWhite"),v)
        }else throw Error("unknown op")
    }
    var l=d.activeLayer;l.name=o.name;
    if(o.opacity!=null)l.opacity=o.opacity;
    if(o.blend)l.blendMode=BlendMode[o.blend];
    if(o.mask&&!inspectLayer().getBoolean(s('hasUserMask')))throw Error("missing mask");
    d.selection.deselect();d.activeChannels=d.componentChannels;
}
function exportProof(){
    var copy=d.duplicate("FANLESS web",true);
    try{
        if(q.tiff){var t=new TiffSaveOptions();t.embedColorProfile=true;t.layers=false;t.imageCompression=TIFFEncoding.TIFFLZW;copy.saveAs(new File(out+"print.tif"),t,true,Extension.LOWERCASE)}
        if(copy.colorProfileName!=profile)copy.convertProfile(profile,Intent.RELATIVECOLORIMETRIC,true,true);
        copy.bitsPerChannel=BitsPerChannelType.EIGHT;
        var j=new JPEGSaveOptions();j.quality=12;j.embedColorProfile=true;j.formatOptions=FormatOptions.STANDARDBASELINE;
        copy.saveAs(new File(out+"photo.jpg"),j,true,Extension.LOWERCASE)
    }finally{copy.close(SaveOptions.DONOTSAVECHANGES)}
}
try{
    app.preferences.rulerUnits=Units.PIXELS;app.displayDialogs=N;
    start();
    for(var i=0;i<q.ops.length;i++){state("EDIT\t"+q.ops[i].name);act(q.ops[i],i)}
    var o=new PhotoshopSaveOptions();o.layers=true;o.embedColorProfile=true;o.alphaChannels=true;
    var target=new File(out+"layers.psd");if(target.exists)throw Error("output collision");
    d.saveAs(target,o,true,Extension.LOWERCASE);
    d.close(SaveOptions.DONOTSAVECHANGES);d=null;
    d=app.open(target);audit(d);exportProof();state("DONE")
}catch(e){state("FAILED\t"+e.line+"\t"+e.number+"\t"+e);throw e}
finally{if(d)try{d.close(SaveOptions.DONOTSAVECHANGES)}catch(ignore){}
    app.preferences.rulerUnits=units;app.displayDialogs=old;if(prior)try{app.activeDocument=prior}catch(ignored){}
}
return "FANLESS_OK"
})(q);
