
import java.io.;

Class A
 { 
 int[] a1;
 int []a2;
 int a3[];
 int a4=new int[2];
 a1=new int[2];
 a2=new int[2];
 a3=new int[2];
 static void display()
  {
  System.out.println(a1[1]);
  System.out.println(a2[1]);
  System.out.println(a3[1]);
  System.out.println(a4[1]);
}

public static void main(String args[]){
a1[0]=10;
a2[0]=10;
a3[0]=10;
a4[0]=10;
a1[1]=20;
a2[1]=20;
a3[1]=20;
a4[1]=20;
display();
System.out.println(a1[0]);
System.out.println(a2[0]);
System.out.println(a3[0]);
System.out.println(a4[0]);
}
}