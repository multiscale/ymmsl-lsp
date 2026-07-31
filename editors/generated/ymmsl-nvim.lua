-- YMMSL Neovim Configuration (Pure Native LSP - No Plugins Required)
vim.filetype.add({
  extension = {
    ymmsl = 'ymmsl',
    ['ymmsl.yaml'] = 'ymmsl',
    ['ymmsl.yml'] = 'ymmsl',
  },
})

vim.api.nvim_create_autocmd('FileType', {
  pattern = 'ymmsl',
  callback = function(args)
    vim.lsp.start({
      name = 'ymmsl',
      cmd = { '/home/krig/Git/ymmsl_ls/scripts/launch_language_server.sh' },
      root_dir = vim.fs.root(args.buf, { '.git', 'package.json' }) or vim.fn.getcwd(),
      cmd_env = {
        YMMSL_PATH = os.getenv('YMMSL_PATH') or '',
      },
    })
  end,
})