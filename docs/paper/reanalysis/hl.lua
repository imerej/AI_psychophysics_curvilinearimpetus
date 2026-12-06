local function esc(t) return t:gsub("&","&amp;"):gsub("<","&lt;"):gsub(">","&gt;") end
local function run(t, it)
  local rpr = '<w:rPr>' .. (it and '<w:i/>' or '') .. '<w:highlight w:val="yellow"/></w:rPr>'
  return pandoc.RawInline('openxml', '<w:r>'..rpr..'<w:t xml:space="preserve">'..esc(t)..'</w:t></w:r>')
end
local function conv(inls, it, out)
  for _, el in ipairs(inls) do
    if el.t == 'Str' then table.insert(out, run(el.text, it))
    elseif el.t == 'Space' or el.t == 'SoftBreak' then table.insert(out, run(' ', it))
    elseif el.t == 'Emph' then conv(el.content, true, out)
    elseif el.t == 'Span' or el.t == 'Strong' then conv(el.content, it, out)
    elseif el.t == 'Math' then table.insert(out, el)
    else table.insert(out, run(pandoc.utils.stringify(el), it)) end
  end
  return out
end
function Span(el)
  if el.classes:includes('mark') then return conv(el.content, false, {}) end
end
