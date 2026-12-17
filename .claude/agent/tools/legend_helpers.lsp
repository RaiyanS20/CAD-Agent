;; Draws a SYMBOL / QTY / DESCRIPTION legend table in model space in the reference's style. Load draw_helpers.lsp first, then call (lg:table ...).
(vl-load-com)

;; move an object so its bounding-box centre lands on cx,cy
(defun lg:centre (o cx cy / mn mx)
  (vla-getboundingbox o 'mn 'mx)
  (setq mn (vlax-safearray->list mn) mx (vlax-safearray->list mx))
  (vla-move o (vlax-3d-point (/ (+ (car mn) (car mx)) 2.0) (/ (+ (cadr mn) (cadr mx)) 2.0) 0)
              (vlax-3d-point cx cy 0))
  o)

;; scale an object about its centre so its larger side equals size
(defun lg:fit (o size / mn mx w)
  (vla-getboundingbox o 'mn 'mx)
  (setq mn (vlax-safearray->list mn) mx (vlax-safearray->list mx))
  (setq w (max (- (car mx) (car mn)) (- (cadr mx) (cadr mn))))
  (if (> w 0) (vla-scaleentity o (vla-get-insertionpoint o) (/ size w)))
  o)

;; symbol spec forms, drawn centred on cx,cy:
;;   ("BLOCK" name size rot)        block insert scaled to size
;;   ("BUBBLE" text)                MISC CIRCLE bubble (dh:bubble)
;;   ("PL" color width length)      horizontal polyline sample
;;   ("LINK" color)                 line with small circle (desk group link)
;;   ("FLAG" color)                 review flag circle
(defun lg:symbol (spec cx cy layer / k o)
  (setq k (car spec))
  (cond
    ((= k "BLOCK")
     (setq o (dh:ins (cadr spec) cx cy (cadddr spec) 1.0 layer))
     (lg:fit o (caddr spec))
     (lg:centre o cx cy))
    ((= k "BUBBLE") (dh:bubble cx cy (cadr spec) layer))
    ((= k "PL")
     (dh:pl (list (- cx (/ (cadddr spec) 2.0)) cy (+ cx (/ (cadddr spec) 2.0)) cy) nil layer (cadr spec) (caddr spec)))
    ((= k "LINK")
     (vla-put-color (dh:line (- cx 450) cy (+ cx 300) cy layer) (cadr spec))
     (vla-put-color (dh:circle (- cx 450) cy 90.0 layer) (cadr spec)))
    ((= k "FLAG") (vla-put-color (dh:circle cx cy 300.0 layer) (cadr spec)))))

;; mtext with a fixed width
(defun lg:mtext (x y h w str layer / o)
  (setq o (dh:text x y h str layer))
  (vla-put-width o w)
  o)

;; rows: list of (spec qty-string description); notes: list of strings (may be nil)
;; x0,ytop: top-left corner. Returns the bottom y.
(defun lg:table (x0 ytop title rows notes layer / cs cq cd w hh y rh o top)
  (setq cs 1800.0 cq 900.0 cd 8300.0 w (+ cs cq cd) hh 160.0)
  (dh:text x0 (+ ytop 420.0) 250.0 (strcat "{\\fArial|b1;" title "}") layer)
  (setq top ytop y (- ytop 450.0))
  (dh:text (+ x0 120) (- ytop 130) 180.0 "{\\fArial|b1;SYMBOL}" layer)
  (dh:text (+ x0 cs 120) (- ytop 130) 180.0 "{\\fArial|b1;QTY}" layer)
  (dh:text (+ x0 cs cq 120) (- ytop 130) 180.0 "{\\fArial|b1;DESCRIPTION}" layer)
  (dh:line x0 y (+ x0 w) y layer)
  (foreach r rows
    (setq o (lg:mtext (+ x0 cs cq 120) (- y 120) 150.0 (- cd 240) (strcat "{\\fArial|b0;" (caddr r) "}") layer))
    (vla-getboundingbox o 'mn 'mx)
    (setq rh (max 800.0 (+ (- (- y 120) (cadr (vlax-safearray->list mn))) 300.0)))
    (lg:symbol (car r) (+ x0 (/ cs 2.0)) (- y (/ rh 2.0)) layer)
    (dh:text (+ x0 cs 150) (- y (/ rh 2.0) -90) 150.0 (cadr r) layer)
    (setq y (- y rh))
    (dh:line x0 y (+ x0 w) y layer))
  (dh:line (+ x0 cs) top (+ x0 cs) y layer)
  (dh:line (+ x0 cs cq) top (+ x0 cs cq) y layer)
  (dh:pl (list x0 top (+ x0 w) top (+ x0 w) y x0 y) T layer nil nil)
  (if notes
    (progn
      (setq y (- y 350.0))
      (dh:text x0 y 180.0 "{\\fArial|b1;NOTES:}" layer)
      (setq y (- y 300.0))
      (setq o (lg:mtext x0 y 150.0 w (strcat "{\\fArial|b0;" (apply 'strcat (mapcar '(lambda (n) (strcat n "\\P")) notes)) "}") layer))
      (vla-getboundingbox o 'mn 'mx)
      (setq y (cadr (vlax-safearray->list mn)))))
  y)
