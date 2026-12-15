extends RefCounted
# Stock 4.7.2 RSCC tiles use Zstandard blocks. Keep the original encoded resource
# and all unrelated compressed blocks. Locate the complete surface-0 vertex buffer
# by its stored length, prefix AND byte-for-byte equality across every block.
const MAGIC := 0x43435352
const BLOCK := 4096
const ZSTD := FileAccess.COMPRESSION_ZSTD

static func layout(raw: PackedByteArray) -> Dictionary:
    if raw.size()<24 or raw.decode_u32(0)!=MAGIC or raw.decode_u32(raw.size()-4)!=MAGIC:
        return {}
    if raw.decode_u32(4)!=ZSTD or raw.decode_u32(8)!=BLOCK:
        return {}
    var size := raw.decode_u32(12)
    var count := int(size/BLOCK)+1
    var offset := 16+4*count
    if offset>=raw.size()-4 or size<BLOCK:
        return {}
    var offsets := PackedInt32Array()
    offsets.append(offset)
    for i in count:
        offset+=raw.decode_u32(16+4*i)
        if offset>raw.size()-4:
            return {}
        offsets.append(offset)
    if offset!=raw.size()-4:
        return {}
    return {"count":count,"size":size,"offsets":offsets}

static func locate(data: PackedByteArray, original: PackedByteArray) -> int:
    if original.size()<64 or data.size()!=BLOCK:
        return -1
    var prefix := original.slice(0,64)
    var found := -1
    for i in range(20,BLOCK-63):
        if data.decode_u32(i-4)==original.size() and data.decode_u32(i-8)==31 and data.slice(i-20,i-8).get_string_from_ascii()=="vertex_data" and data.slice(i,i+64)==prefix:
            if found!=-1:
                return -1
            found=i
    return found

static func sync(src: String, target: String, before: PackedByteArray, after: PackedByteArray, write: bool) -> Dictionary:
    var raw := FileAccess.get_file_as_bytes(src)
    var desc := layout(raw)
    if not desc or before.size()!=after.size():
        return {}
    var offsets: PackedInt32Array = desc.offsets
    var first := raw.slice(offsets[0],offsets[1]).decompress(BLOCK,ZSTD)
    var start := locate(first,before)
    var end := start+before.size()
    if start<0 or end>desc.size:
        return {}
    var output := PackedByteArray()
    var post := PackedInt32Array()
    if write:
        output=raw.slice(0,offsets[0])
    else:
        output=FileAccess.get_file_as_bytes(target)
        var proof := layout(output)
        if not proof or raw.slice(0,16)!=output.slice(0,16):
            return {}
        post=proof.offsets
    var touched := PackedInt32Array()
    var covered := 0
    for i in int(desc.count):
        var chunk := raw.slice(offsets[i],offsets[i+1])
        var base := i*BLOCK
        var length := mini(BLOCK,desc.size-base)
        var lo := maxi(base,start)
        var hi := mini(base+length,end)
        var different := false
        var expected := PackedByteArray()
        if lo<hi:
            var plain := first if i==0 else chunk.decompress(length,ZSTD)
            var old := before.slice(lo-start,hi-start)
            if plain.size()!=length or plain.slice(lo-base,hi-base)!=old:
                print('block mismatch at ',i,' range=',lo,' ',hi,' size=',plain.size(),' hash=',hash(before) & 0xffffffff,' new=',hash(after) & 0xffffffff)
                return {}
            covered+=hi-lo
            var part := after.slice(lo-start,hi-start)
            if old!=part:
                different=true
                touched.append(i)
                expected=plain.slice(0,lo-base)
                expected.append_array(part)
                expected.append_array(plain.slice(hi-base))
                if expected.size()!=length:
                    return {}
        if write:
            if different:
                chunk=expected.compress(ZSTD)
                if chunk.is_empty():
                    return {}
            output.encode_u32(16+4*i,chunk.size())
            output.append_array(chunk)
        else:
            var candidate := output.slice(post[i],post[i+1])
            if different:
                if candidate.decompress(length,ZSTD)!=expected:
                    return {}
            elif candidate!=chunk:
                return {}
    if covered!=before.size():
        return {}
    if write:
        output.append_array(raw.slice(raw.size()-4))
        var f := FileAccess.open(target,FileAccess.WRITE)
        if not f or not f.store_buffer(output):
            return {}
        f.close()
    return {"blocks":desc.count,"touched":Array(touched),"vertex_offset":start,"verified_bytes":covered,"uncompressed":desc.size}
