;;; ymmsl-mode.el --- YMMSL Eglot integration (Auto-generated) -*- lexical-binding: t; -*-

(define-derived-mode ymmsl-mode prog-mode "YMMSL"
  "Major mode for YMMSL files.")

(add-to-list 'auto-mode-alist '("\\.ymmsl\\'" . ymmsl-mode))

(with-eval-after-load 'eglot
  (add-to-list 'eglot-server-programs
               '(ymmsl-mode . ("/home/krig/Git/ymmsl_ls/scripts/launch_language_server.sh"))))

(provide 'ymmsl-mode)