augroup mdx_filetype
  autocmd!
  autocmd BufNewFile,BufRead,BufFilePost *.mdx setlocal filetype=markdown
  autocmd BufNewFile,BufRead,BufFilePost *.mdx call s:MdxSyntax()
augroup END

function! s:MdxSyntax() abort
  " syntax include is a no-op while b:current_syntax is set, and sets it to
  " the included name.
  unlet! b:current_syntax
  syntax include @mdxEsm syntax/javascript.vim
  unlet! b:current_syntax

  syntax region mdxEsmLine
        \ start=/^\s*\%(import\|export\)\s/ end=/$/
        \ contains=@mdxEsm keepend

  let b:current_syntax = 'markdown'
endfunction
