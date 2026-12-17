;; Small drawing helpers for the active drawing (layers, block inserts with attributes, polylines, text, review flags). Load, then call dh:* functions.
(vl-load-com)
(setq *dh-doc* (vla-get-activedocument (vlax-get-acad-object)))
(setq *dh-ms* (vla-get-modelspace *dh-doc*))

(defun dh:layer (name col / l)
  (setq l (vl-catch-all-apply 'vla-item (list (vla-get-layers *dh-doc*) name)))
  (if (vl-catch-all-error-p l) (setq l (vla-add (vla-get-layers *dh-doc*) name)))
  (vla-put-color l col)
  l)

(defun dh:d2r (a) (* pi (/ a 180.0)))

;; insert block; rot in degrees; returns object
(defun dh:ins (blk x y rot sc layer / o)
  (setq o (vla-insertblock *dh-ms* (vlax-3d-point x y 0) blk sc sc sc (dh:d2r rot)))
  (vla-put-layer o layer)
  o)

;; set attribute TAG on an insert
(defun dh:att (o tag val)
  (foreach a (vlax-invoke o 'GetAttributes)
    (if (= (strcase (vla-get-tagstring a)) (strcase tag)) (vla-put-textstring a val)))
  o)

;; circuit bubble (MISC CIRCLE from reference): circle centre lands on cx,cy
(defun dh:bubble (cx cy txt layer / s)
  (setq s 0.57)
  (dh:att (dh:ins "MISC CIRCLE" (+ cx (* s 1438.2)) (- cy (* s 83.7)) 0.0 s layer) "REF" txt))

;; lightweight polyline from flat list (x y x y ...)
(defun dh:pl (flat closed layer col width / arr o)
  (setq arr (vlax-make-safearray vlax-vbDouble (cons 0 (1- (length flat)))))
  (vlax-safearray-fill arr flat)
  (setq o (vla-addlightweightpolyline *dh-ms* arr))
  (if closed (vla-put-closed o :vlax-true))
  (vla-put-layer o layer)
  (if col (vla-put-color o col))
  (if width (vla-put-constantwidth o width))
  o)

(defun dh:line (x1 y1 x2 y2 layer / o)
  (setq o (vla-addline *dh-ms* (vlax-3d-point x1 y1 0) (vlax-3d-point x2 y2 0)))
  (vla-put-layer o layer)
  o)

(defun dh:text (x y h str layer / o)
  (setq o (vla-addmtext *dh-ms* (vlax-3d-point x y 0) 0.0 str))
  (vla-put-height o h)
  (vla-put-layer o layer)
  o)

(defun dh:circle (x y r layer / o)
  (setq o (vla-addcircle *dh-ms* (vlax-3d-point x y 0) r))
  (vla-put-layer o layer)
  o)

;; review flag: circle and label on the flags layer
(defun dh:flag (x y label layer)
  (dh:circle x y 450.0 layer)
  (dh:text (+ x 480.0) (+ y 150.0) 250.0 label layer))

;; count entities per layer for a list of layer names
(defun dh:counts (names / out ss)
  (foreach n names
    (setq ss (ssget "_X" (list '(410 . "Model") (cons 8 n))))
    (setq out (cons (cons n (if ss (sslength ss) 0)) out)))
  (reverse out))
