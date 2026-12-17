;; Read-only dump of a DWG to TSV files (layers, styles, blocks, entities). Usage: (dd:dump "C:\\path\\file.dwg" "C:/out/prefix") via ObjectDBX, or (dd:dump-active "C:/out/prefix") for the drawing open in the editor. Write output to C:/CAD-Agent/.claude/agent/work/.
(vl-load-com)

(defun dd:get (o p / r)
  (setq r (vl-catch-all-apply 'vlax-get (list o p)))
  (if (vl-catch-all-error-p r) nil r))

(defun dd:s (v)
  (cond ((null v) "")
        ((= (type v) 'STR) (vl-string-translate "\t\n\r" "   " v))
        ((= (type v) 'REAL) (rtos v 2 3))
        ((= (type v) 'INT) (itoa v))
        ((= (type v) 'SYM) (vl-symbol-name v))
        (T (vl-princ-to-string v))))

(defun dd:join (lst sep / out)
  (setq out "")
  (foreach x lst (setq out (if (= out "") (dd:s x) (strcat out sep (dd:s x)))))
  out)

;; flat coordinate list -> "x,y;x,y" using stride n (2 or 3)
(defun dd:coords (flat n / out pt)
  (setq out '())
  (while flat
    (setq out (cons (strcat (rtos (car flat) 2 1) "," (rtos (cadr flat) 2 1)) out))
    (repeat n (setq flat (cdr flat))))
  (dd:join (reverse out) ";"))

(defun dd:pt (p) (if p (strcat (rtos (car p) 2 1) "\t" (rtos (cadr p) 2 1)) "\t"))

(defun dd:bbox (o / mn mx r)
  (setq r (vl-catch-all-apply 'vla-getboundingbox (list o 'mn 'mx)))
  (if (or (vl-catch-all-error-p r) (null mn)) ""
    (progn
      (setq mn (vlax-safearray->list mn) mx (vlax-safearray->list mx))
      (strcat (rtos (car mn) 2 1) "," (rtos (cadr mn) 2 1) "," (rtos (car mx) 2 1) "," (rtos (cadr mx) 2 1)))))

(defun dd:atts (o / out r)
  (setq out '())
  (if (= (dd:get o 'HasAttributes) -1)
    (progn
      (setq r (vl-catch-all-apply 'vlax-invoke (list o 'GetAttributes)))
      (if (not (vl-catch-all-error-p r))
        (foreach a r (setq out (cons (strcat (dd:s (dd:get a 'TagString)) "=" (dd:s (dd:get a 'TextString))) out))))))
  (dd:join (reverse out) "|"))

;; one TSV row for an entity
(defun dd:row (o space / typ pt rot sx sy nm ht st tx geo p2)
  (setq typ (vla-get-objectname o) pt nil rot nil sx nil sy nil nm nil ht nil st nil tx nil geo nil)
  (cond
    ((= typ "AcDbLine")
     (setq pt (dd:get o 'StartPoint) p2 (dd:get o 'EndPoint)
           geo (strcat (rtos (car p2) 2 1) "," (rtos (cadr p2) 2 1))))
    ((= typ "AcDbArc")
     (setq pt (dd:get o 'Center)
           geo (strcat "r=" (dd:s (dd:get o 'Radius)) ";a0=" (dd:s (dd:get o 'StartAngle)) ";a1=" (dd:s (dd:get o 'EndAngle)))))
    ((= typ "AcDbCircle")
     (setq pt (dd:get o 'Center) geo (strcat "r=" (dd:s (dd:get o 'Radius)))))
    ((= typ "AcDbPolyline")
     (setq geo (strcat (if (= (dd:get o 'Closed) -1) "C:" "O:") (dd:coords (dd:get o 'Coordinates) 2))
           pt (list (car (dd:get o 'Coordinates)) (cadr (dd:get o 'Coordinates)))))
    ((wcmatch typ "AcDb2dPolyline,AcDb3dPolyline")
     (setq geo (strcat (if (= (dd:get o 'Closed) -1) "C:" "O:") (dd:coords (dd:get o 'Coordinates) 3))))
    ((= typ "AcDbSpline")
     (setq geo (strcat "fit:" (dd:coords (dd:get o 'FitPoints) 3) "|ctl:" (dd:coords (dd:get o 'ControlPoints) 3))))
    ((= typ "AcDbText")
     (setq pt (dd:get o 'InsertionPoint) tx (dd:get o 'TextString) ht (dd:get o 'Height)
           st (dd:get o 'StyleName) rot (dd:get o 'Rotation)))
    ((= typ "AcDbMText")
     (setq pt (dd:get o 'InsertionPoint) tx (dd:get o 'TextString) ht (dd:get o 'Height)
           st (dd:get o 'StyleName) rot (dd:get o 'Rotation)))
    ((= typ "AcDbBlockReference")
     (setq pt (dd:get o 'InsertionPoint) rot (dd:get o 'Rotation)
           sx (dd:get o 'XScaleFactor) sy (dd:get o 'YScaleFactor)
           nm (cond ((dd:get o 'EffectiveName)) ((dd:get o 'Name)))
           tx (dd:atts o)))
    ((= typ "AcDbHatch") (setq nm (dd:get o 'PatternName)))
    ((wcmatch typ "*Dimension") (setq tx (dd:get o 'TextOverride) ht (dd:get o 'Measurement)))
    ((= typ "AcDbMLeader") (setq tx (dd:get o 'TextString)))
  )
  (strcat space "\t" (dd:s (dd:get o 'Handle)) "\t" typ "\t" (dd:s (dd:get o 'Layer)) "\t"
          (dd:s (dd:get o 'Color)) "\t" (dd:s (dd:get o 'Linetype)) "\t" (dd:s (dd:get o 'Lineweight)) "\t"
          (dd:pt pt) "\t" (dd:s rot) "\t" (dd:s sx) "\t" (dd:s sy) "\t" (dd:s nm) "\t" (dd:s ht) "\t"
          (dd:s st) "\t" (dd:s tx) "\t" (dd:s geo) "\t" (dd:bbox o)))

;; viewports of the drawing open in the editor: paper size/centre, view centre (DCS), target (WCS), frozen layers (DXF 331)
(defun dd:dump-viewports (fname / f ss i e d fr tg)
  (setq f (open fname "w") i 0 ss (ssget "_X" '((0 . "VIEWPORT"))))
  (write-line "layout\tid\tpaper_cx\tpaper_cy\tpaper_w\tpaper_h\tview_cx\tview_cy\tview_h\ttwist\ttarget_x\ttarget_y\tfrozen_layers" f)
  (repeat (if ss (sslength ss) 0)
    (setq e (ssname ss i) i (1+ i) d (entget e) fr nil tg (cdr (assoc 17 d)))
    (foreach p d (if (= (car p) 331) (setq fr (cons (cdr (assoc 2 (entget (cdr p)))) fr))))
    (write-line (strcat (cdr (assoc 410 d)) "\t" (itoa (cdr (assoc 69 d))) "\t"
       (rtos (car (cdr (assoc 10 d))) 2 1) "\t" (rtos (cadr (cdr (assoc 10 d))) 2 1) "\t"
       (rtos (cdr (assoc 40 d)) 2 1) "\t" (rtos (cdr (assoc 41 d)) 2 1) "\t"
       (rtos (car (cdr (assoc 12 d))) 2 1) "\t" (rtos (cadr (cdr (assoc 12 d))) 2 1) "\t"
       (rtos (cdr (assoc 45 d)) 2 1) "\t" (rtos (cdr (assoc 51 d)) 2 4) "\t"
       (rtos (car tg) 2 1) "\t" (rtos (cadr tg) 2 1) "\t" (dd:join (reverse fr) "|")) f))
  (close f)
  (if ss (sslength ss) 0))

;; dump the drawing that is open in the editor (use when ObjectDBX crashes on a file; open it read-only first)
(defun dd:dump-active (prefix)
  (dd:write-all (vla-get-activedocument (vlax-get-acad-object)) prefix))

(defun dd:dump (path prefix / doc r out)
  (setq doc (vla-getinterfaceobject (vlax-get-acad-object) "ObjectDBX.AxDbDocument.27"))
  (setq r (vl-catch-all-apply 'vla-open (list doc path)))
  (if (vl-catch-all-error-p r)
    (progn (vlax-release-object doc) (strcat "OPEN FAILED: " (vl-catch-all-error-message r)))
    (progn (setq out (dd:write-all doc prefix)) (vlax-release-object doc) out)))

(defun dd:write-all (doc prefix / f n bn lay)
    (progn
      ;; layers
      (setq f (open (strcat prefix "_layers.tsv") "w" "utf8"))
      (write-line "name\tcolor\ttruecolor\tlinetype\tlineweight\ton\tfrozen\tlocked\tplottable\tdescription" f)
      (vlax-for l (vla-get-layers doc)
        (write-line (strcat (dd:s (dd:get l 'Name)) "\t" (dd:s (dd:get l 'Color)) "\t"
                            (dd:s (vl-catch-all-apply '(lambda () (vla-get-colorname (vla-get-truecolor l))))) "\t"
                            (dd:s (dd:get l 'Linetype)) "\t" (dd:s (dd:get l 'Lineweight)) "\t"
                            (dd:s (dd:get l 'LayerOn)) "\t" (dd:s (dd:get l 'Freeze)) "\t" (dd:s (dd:get l 'Lock)) "\t"
                            (dd:s (dd:get l 'Plottable)) "\t" (dd:s (dd:get l 'Description))) f))
      (close f)
      ;; text styles
      (setq f (open (strcat prefix "_styles.tsv") "w" "utf8"))
      (write-line "name\tfont\tbigfont\theight\twidth" f)
      (vlax-for s (vla-get-textstyles doc)
        (write-line (strcat (dd:s (dd:get s 'Name)) "\t" (dd:s (dd:get s 'FontFile)) "\t" (dd:s (dd:get s 'BigFontFile)) "\t"
                            (dd:s (dd:get s 'Height)) "\t" (dd:s (dd:get s 'Width))) f))
      (close f)
      ;; blocks summary + entities (model, layouts, block definitions)
      (setq f (open (strcat prefix "_blocks.tsv") "w" "utf8"))
      (write-line "name\tis_layout\tis_xref\tpath\tentities\tattdefs\tdynamic" f)
      (vlax-for b (vla-get-blocks doc)
        (setq n 0 lay '())
        (vlax-for e b
          (setq n (1+ n))
          (if (= (vla-get-objectname e) "AcDbAttributeDefinition")
            (setq lay (cons (strcat (dd:s (dd:get e 'TagString)) ":" (dd:s (dd:get e 'PromptString)) ":" (dd:s (dd:get e 'TextString))) lay))))
        (write-line (strcat (dd:s (dd:get b 'Name)) "\t" (dd:s (dd:get b 'IsLayout)) "\t" (dd:s (dd:get b 'IsXRef)) "\t"
                            (dd:s (dd:get b 'Path)) "\t" (itoa n) "\t" (dd:join (reverse lay) "|") "\t"
                            (dd:s (dd:get b 'IsDynamicBlock))) f))
      (close f)
      (setq f (open (strcat prefix "_ents.tsv") "w" "utf8") n 0)
      (write-line "space\thandle\ttype\tlayer\tcolor\tlinetype\tlineweight\tx\ty\trot\tsx\tsy\tname\theight\tstyle\ttext\tgeom\tbbox" f)
      (vlax-for b (vla-get-blocks doc)
        (setq bn (dd:get b 'Name))
        (cond
          ((= (dd:get b 'IsXRef) -1) nil)
          ((= (dd:get b 'IsLayout) -1)
           (setq bn (strcat "L:" (dd:s (vl-catch-all-apply '(lambda () (vla-get-name (vla-get-layout b)))))))
           (vlax-for e b (write-line (dd:row e bn) f) (setq n (1+ n))))
          (T (vlax-for e b (write-line (dd:row e (strcat "B:" bn)) f) (setq n (1+ n))))))
      (close f)
      (list "rows" n)))
